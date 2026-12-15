"""
Événements du Payment Service (format détaillé dans le README, « Événements »).

  orders.events   --order.created-->                 Payment Service (crée un paiement PENDING)
  Payment Service --order.paid / payment.failed-->   payments.events

SÉCURITÉ : aucun événement ne contient de donnée de carte.
"""

import logging
import threading
from datetime import datetime, timezone

import redis
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.event_bus import RECONNECT_SECONDS, InvalidEventError, StreamConsumer, publish
from app.models import OutboxEventRow
from app.payment_service import PaymentService
from app.schemas import OrderCreatedEvent

logger = logging.getLogger("payment.events")

ORDERS_STREAM = "orders.events"
PAYMENTS_STREAM = "payments.events"
CONSUMER_GROUP = "payment-service"
OUTBOX_INTERVAL_SECONDS = 0.5


# --- Consommation : order.created -----------------------------------------------


def handle_order_created(event: dict[str, str]) -> None:
    """Prépare le paiement. Rien n'est débité : le client doit encore saisir sa carte."""
    try:
        order = OrderCreatedEvent.model_validate(event)
    except ValidationError as error:
        raise InvalidEventError(str(error)) from error

    with SessionLocal() as session:
        created = PaymentService(session).create_payment(order.order_id, order.amount_cents)
    if created:
        logger.info("Commande %s : paiement de %d centimes en attente", order.order_id, order.amount_cents)
    else:
        logger.info("Commande %s : paiement déjà créé, événement ignoré", order.order_id)


def create_consumer(client: redis.Redis) -> StreamConsumer:
    return StreamConsumer(client, ORDERS_STREAM, CONSUMER_GROUP, handle_order_created)


# --- Publication : order.paid et payment.failed ----------------------------------


def to_event(row: OutboxEventRow) -> dict[str, str]:
    event = {
        "event_id": row.id,
        "event_type": row.event_type,
        "order_id": row.order_id,
        "amount_cents": str(row.amount_cents),
        "occurred_at": row.occurred_at.isoformat(),
    }
    if row.reason:
        event["reason"] = row.reason
    return event


def publish_pending_events(client: redis.Redis, stream: str = PAYMENTS_STREAM) -> int:
    """Publie les résultats en attente dans outbox_events et renvoie leur nombre.

    Si Redis échoue, rien n'est marqué publié : on recommencera. Un arrêt juste après
    XADD peut publier deux fois le même événement ; l'Order Service est idempotent.
    """
    with SessionLocal() as session:
        rows = session.scalars(
            select(OutboxEventRow)
            .where(OutboxEventRow.published_at.is_(None))
            .order_by(OutboxEventRow.occurred_at)
            .limit(100)
            .with_for_update(skip_locked=True)  # deux instances ne publient pas les mêmes lignes
        ).all()
        for row in rows:
            publish(client, stream, to_event(row))
            row.published_at = datetime.now(timezone.utc)
            logger.info("%s publié pour la commande %s", row.event_type, row.order_id)
        session.commit()
        return len(rows)


class OutboxPublisher(threading.Thread):
    """Publie régulièrement, en arrière-plan, les événements enregistrés avec les paiements."""

    def __init__(self, client: redis.Redis):
        super().__init__(name="outbox-publisher", daemon=True)
        self.client = client
        self.stopping = threading.Event()

    def run(self) -> None:
        delay = 0.0
        while not self.stopping.wait(delay):
            try:
                publish_pending_events(self.client)
                delay = OUTBOX_INTERVAL_SECONDS
            except (redis.RedisError, SQLAlchemyError) as error:
                logger.warning("Publication impossible (%s), nouvel essai dans %d s", error, RECONNECT_SECONDS)
                delay = RECONNECT_SECONDS

    def stop(self) -> None:
        self.stopping.set()
