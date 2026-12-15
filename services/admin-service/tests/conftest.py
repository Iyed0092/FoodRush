"""Outils partagés par les tests de l'Admin Service."""

from uuid import uuid4

import grpc
import pytest

from app.database import SessionLocal
from app.event_bus import DEAD_LETTER_STREAM, connect
from app.generated import order_pb2
from app.models import SoldOrderRow


def order_item(product_id, quantity, unit_price_cents, total_price_cents, extras=(), sauces=(), beverage=None):
    """Une ligne de commande telle que GetOrder la renvoie. extras/sauces : (id, portions, prix)."""
    item = order_pb2.OrderItem(
        id=str(uuid4()),
        base_product=order_pb2.SelectedBaseProduct(
            base_product_id=product_id, quantity=quantity, unit_price_cents=unit_price_cents
        ),
        extras=[order_pb2.SelectedExtra(extra_id=i, quantity=q, unit_price_cents=p) for i, q, p in extras],
        sauces=[order_pb2.SelectedSauce(sauce_id=i, quantity=q, unit_price_cents=p) for i, q, p in sauces],
        total_price_cents=total_price_cents,
    )
    if beverage:
        beverage_id, quantity, price = beverage
        item.beverage.CopyFrom(
            order_pb2.SelectedBeverage(beverage_id=beverage_id, quantity=quantity, unit_price_cents=price)
        )
    return item


def paid_order(*items) -> order_pb2.Order:
    return order_pb2.Order(
        id=str(uuid4()),
        items=list(items),
        total_price_cents=sum(item.total_price_cents for item in items),
        status=order_pb2.PAID,
    )


class Unavailable(grpc.RpcError):
    """Ce que lève un client gRPC quand le service appelé est arrêté."""

    def code(self):
        return grpc.StatusCode.UNAVAILABLE


class FakeOrders:
    """Remplace l'Order Service : renvoie les commandes connues, None sinon."""

    def __init__(self, *orders):
        self.orders = {order.id: order for order in orders}
        self.available = True
        self.calls = 0

    def get_order(self, order_id):
        self.calls += 1
        if not self.available:
            raise Unavailable()
        return self.orders.get(order_id)


def paid_event(order_id: str, event_type: str = "order.paid") -> dict[str, str]:
    return {
        "event_id": str(uuid4()),
        "event_type": event_type,
        "order_id": order_id,
        "amount_cents": "1000",
        "occurred_at": "2026-12-15T12:00:00+00:00",
    }


@pytest.fixture
def recorded():
    """Liste des commandes enregistrées par un test ; leurs ventes sont supprimées à la fin."""
    order_ids = []
    yield order_ids
    with SessionLocal() as session:
        for order_id in order_ids:
            row = session.get(SoldOrderRow, order_id)
            if row is not None:
                session.delete(row)  # les lignes suivent (cascade)
        session.commit()


@pytest.fixture
def redis_client():
    return connect()


@pytest.fixture
def make_stream(redis_client):
    """Crée des noms de streams réservés au test : le service en cours d'exécution ne les lit pas."""
    streams = []

    def make() -> str:
        streams.append(f"test.{uuid4()}")
        return streams[-1]

    yield make
    for message_id, event in redis_client.xrange(DEAD_LETTER_STREAM):
        if event["source"].split("/")[0] in streams:
            redis_client.xdel(DEAD_LETTER_STREAM, message_id)
    if streams:
        redis_client.delete(*streams)
