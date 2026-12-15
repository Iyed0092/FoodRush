"""
Tables PostgreSQL du Payment Service, décrites avec SQLAlchemy.

  payments 1──N payment_attempts
  outbox_events : événements à publier sur Redis (voir events.py)

order_id désigne une commande de l'ORDER SERVICE, qui vit dans une autre base :
c'est une référence logique, sans clé étrangère SQL.

SÉCURITÉ : aucune colonne pour le numéro de carte complet ni pour le CVV.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PaymentRow(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # UUID
    # unique : PostgreSQL garantit au plus UN paiement par commande, même si
    # l'événement "order.created" est reçu plusieurs fois.
    order_id: Mapped[str] = mapped_column(String(36), unique=True)
    amount_cents: Mapped[int]
    status: Mapped[str] = mapped_column(String(30))
    failure_reason: Mapped[str] = mapped_column(String(200))  # raison du dernier refus, vide sinon
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    attempts: Mapped[list["PaymentAttemptRow"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="PaymentAttemptRow.created_at"
    )


class PaymentAttemptRow(Base):
    """Une carte présentée pour un paiement, acceptée ou refusée."""

    __tablename__ = "payment_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # UUID
    payment_id: Mapped[str] = mapped_column(ForeignKey("payments.id"), index=True)
    card_brand: Mapped[str] = mapped_column(String(20))
    card_last4: Mapped[str] = mapped_column(String(4))
    card_holder: Mapped[str] = mapped_column(String(100))
    expiry_month: Mapped[int]
    expiry_year: Mapped[int]
    failure_reason: Mapped[str] = mapped_column(String(200))  # vide si la carte a été acceptée
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OutboxEventRow(Base):
    """Résultat enregistré dans la MÊME transaction que le paiement, puis publié sur Redis.
    published_at vide = pas encore publié."""

    __tablename__ = "outbox_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # UUID = event_id
    event_type: Mapped[str] = mapped_column(String(50))
    order_id: Mapped[str] = mapped_column(String(36))
    amount_cents: Mapped[int]
    reason: Mapped[str] = mapped_column(String(200))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
