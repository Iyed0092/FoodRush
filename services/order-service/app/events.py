"""
Événements de l'Order Service (format détaillé dans le README, « Événements »).

  Order Service   --order.created-->                 orders.events
  payments.events --order.paid / payment.failed-->   Order Service

L'Order Service n'appelle JAMAIS le Payment Service directement : si celui-ci (ou
Redis) est arrêté, les commandes sont acceptées et pourront être payées à son retour.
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
from app.order_service import OrderService
from app.schemas import OrderStatus, PaymentEvent

logger = logging.getLogger("order.events")

ORDERS_STREAM = "orders.events"
PAYMENTS_STREAM = "payments.events"
CONSUMER_GROUP = "order-service"
OUTBOX_INTERVAL_SECONDS = 0.5

STATUS_BY_EVENT = {"order.paid": OrderStatus.PAID, "payment.failed": OrderStatus.PAYMENT_FAILED}


# --- Publication : order.created -----------------------------------------------


def to_event(row: OutboxEventRow) -> dict[str, str]:
    return {
        "event_id": row.id,
        "event_type": row.event_type,
        "order_id": row.order_id,
        "amount_cents": str(row.amount_cents),
        "occurred_at": row.occurred_at.isoformat(),
    }


def publish_pending_events(client: redis.Redis, stream: str = ORDERS_STREAM) -> int:
    """Publie les événements en attente dans outbox_events et renvoie leur nombre.

    Si Redis échoue, rien n'est marqué publié : on recommencera. Un arrêt juste après
    XADD peut publier deux fois le même événement ; le Payment Service est idempotent.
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
    """Publie régulièrement, en arrière-plan, les événements enregistrés avec les commandes."""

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


# --- Consommation : order.paid et payment.failed ----------------------------------


def handle_payment_event(event: dict[str, str]) -> None:
    try:
        payment = PaymentEvent.model_validate(event)
    except ValidationError as error:
        raise InvalidEventError(str(error)) from error

    status = STATUS_BY_EVENT[payment.event_type]
    with SessionLocal() as session:
        changed = OrderService(session, catalog=None).set_payment_result(payment.order_id, status)
    if changed:
        logger.info("Commande %s -> %s", payment.order_id, status.value)
    else:
        logger.info("Commande %s déjà à jour ou inconnue : %s ignoré", payment.order_id, payment.event_type)


def create_consumer(client: redis.Redis) -> StreamConsumer:
    return StreamConsumer(client, PAYMENTS_STREAM, CONSUMER_GROUP, handle_payment_event)
