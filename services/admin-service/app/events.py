"""
Événements de l'Admin Service (format détaillé dans le README, « Événements »).

  payments.events --order.paid-->  Admin Service (groupe "admin-service")
                                       │ GetOrder (gRPC) : lignes et prix figés
                                       ▼
                                   sold_orders + sale_lines

L'Admin Service a SON PROPRE consumer group : il reçoit chaque événement en plus de
l'Order Service, sans rien lui retirer. Au premier démarrage, le groupe lit le stream
depuis le début : les commandes payées AVANT son installation sont aussi comptées.
"payment.failed" est confirmé sans effet : un paiement refusé n'est pas une vente.
"""

import logging

import redis
from pydantic import ValidationError

from app.admin_service import AdminService
from app.clients import OrderClient
from app.database import SessionLocal
from app.event_bus import InvalidEventError, StreamConsumer
from app.schemas import PaymentEvent

logger = logging.getLogger("admin.events")

PAYMENTS_STREAM = "payments.events"
CONSUMER_GROUP = "admin-service"


def handle_payment_event(event: dict[str, str], orders: OrderClient) -> None:
    try:
        payment = PaymentEvent.model_validate(event)
    except ValidationError as error:
        raise InvalidEventError(str(error)) from error

    if payment.event_type != "order.paid":
        return

    with SessionLocal() as session:
        service = AdminService(session)
        if service.is_recorded(payment.order_id):  # événement reçu deux fois
            logger.info("Commande %s déjà comptée : événement ignoré", payment.order_id)
            return

        # Order Service arrêté : grpc.RpcError, l'événement n'est pas confirmé et sera repris.
        order = orders.get_order(payment.order_id)
        if order is None:
            raise InvalidEventError(f"Commande payée inconnue de l'Order Service : {payment.order_id}")

        if service.record_paid_order(order, paid_at=payment.occurred_at):
            logger.info("Commande %s : %d ligne(s) vendue(s) enregistrée(s)", order.id, len(order.items))


def create_consumer(client: redis.Redis, orders: OrderClient) -> StreamConsumer:
    return StreamConsumer(client, PAYMENTS_STREAM, CONSUMER_GROUP, lambda event: handle_payment_event(event, orders))

