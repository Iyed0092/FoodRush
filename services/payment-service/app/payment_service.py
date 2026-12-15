"""
Logique métier du Payment Service : paiement SIMULÉ (aucun prestataire, aucune vraie carte).

  1) l'événement "order.created" crée un paiement PENDING, avec le montant de la commande ;
  2) le client présente une carte (submit_payment) :
       acceptée               -> SUCCEEDED
       refusée                -> reste PENDING, le client peut réessayer
       montant trop élevé     -> FAILED, changer de carte n'y ferait rien
"""

import os
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.card import Card
from app.models import OutboxEventRow, PaymentAttemptRow, PaymentRow
from app.schemas import Payment, PaymentStatus

PAYMENT_LIMIT_CENTS = int(os.getenv("PAYMENT_LIMIT_CENTS", "50000"))  # 500 €


class PaymentNotFoundError(Exception):
    """La commande n'a pas (encore) de paiement."""


class PaymentNotPendingError(Exception):
    """Paiement déjà réglé ou refusé définitivement."""


def simulate_payment(card: Card, amount_cents: int) -> tuple[PaymentStatus, str]:
    """Renvoie le nouveau statut du paiement et la raison d'un refus (vide en cas de succès)."""
    if amount_cents > PAYMENT_LIMIT_CENTS:
        return PaymentStatus.FAILED, f"Montant supérieur au plafond de {PAYMENT_LIMIT_CENTS // 100} €."
    reason = card.refusal_reason()
    return (PaymentStatus.PENDING if reason else PaymentStatus.SUCCEEDED), reason


def to_payment(row: PaymentRow) -> Payment:
    last_attempt = row.attempts[-1] if row.attempts else None
    return Payment(
        id=row.id,
        order_id=row.order_id,
        amount_cents=row.amount_cents,
        status=PaymentStatus(row.status),
        failure_reason=row.failure_reason,
        created_at=row.created_at,
        card_brand=last_attempt.card_brand if last_attempt else "",
        card_last4=last_attempt.card_last4 if last_attempt else "",
    )


class PaymentService:
    def __init__(self, session: Session):
        self.session = session

    def create_payment(self, order_id: str, amount_cents: int) -> bool:
        """Crée le paiement à régler. Idempotent : renvoie False s'il existe déjà."""
        if self.get_payment_by_order(order_id):
            return False
        self.session.add(
            PaymentRow(
                id=str(uuid4()),
                order_id=order_id,
                amount_cents=amount_cents,
                status=PaymentStatus.PENDING.value,
                failure_reason="",
                created_at=datetime.now(timezone.utc),
            )
        )
        try:
            self.session.commit()
        except IntegrityError:
            # Une autre instance a traité le même événement entre-temps : son paiement fait foi.
            self.session.rollback()
            if self.get_payment_by_order(order_id) is None:
                raise
            return False
        return True

    def submit_payment(self, order_id: str, card: Card) -> Payment:
        # FOR UPDATE verrouille la ligne : une double soumission attend la fin de la
        # première, puis constate que le paiement n'est plus PENDING.
        row = self.session.scalar(select(PaymentRow).where(PaymentRow.order_id == order_id).with_for_update())
        if row is None:
            raise PaymentNotFoundError(f"Aucun paiement pour la commande : {order_id}")
        if row.status == PaymentStatus.SUCCEEDED.value:
            raise PaymentNotPendingError("Cette commande est déjà payée.")
        if row.status != PaymentStatus.PENDING.value:
            raise PaymentNotPendingError(f"Paiement refusé définitivement. {row.failure_reason}")

        status, reason = simulate_payment(card, row.amount_cents)
        now = datetime.now(timezone.utc)
        row.status = status.value
        row.failure_reason = reason
        row.attempts.append(
            PaymentAttemptRow(
                id=str(uuid4()),
                card_brand=card.brand,
                card_last4=card.last4,
                card_holder=card.holder,
                expiry_month=card.expiry_month,
                expiry_year=card.expiry_year,
                failure_reason=reason,
                created_at=now,
            )
        )
        # Une seule transaction : le résultat et l'événement à publier sont enregistrés ensemble.
        self.session.add(
            OutboxEventRow(
                id=str(uuid4()),
                event_type="order.paid" if status is PaymentStatus.SUCCEEDED else "payment.failed",
                order_id=order_id,
                amount_cents=row.amount_cents,
                reason=reason,
                occurred_at=now,
            )
        )
        payment = to_payment(row)
        self.session.commit()
        return payment

    def get_payment_by_order(self, order_id: str) -> Payment | None:
        row = self.session.scalar(select(PaymentRow).where(PaymentRow.order_id == order_id))
        return to_payment(row) if row else None
