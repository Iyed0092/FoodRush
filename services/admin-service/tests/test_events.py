"""Consommation de "payments.events" avec les VRAIS Redis et PostgreSQL.
L'Order Service est remplacé par FakeOrders pour simuler une panne ou une commande inconnue."""

from uuid import uuid4

import pytest
from conftest import FakeOrders, order_item, paid_event, paid_order

from app.admin_service import AdminService
from app.database import SessionLocal
from app.event_bus import DEAD_LETTER_STREAM, StreamConsumer, publish
from app.events import handle_payment_event


@pytest.fixture
def stream(make_stream):
    return make_stream()


def consumer_for(redis_client, stream, orders):
    consumer = StreamConsumer(
        redis_client, stream, "test-group", lambda event: handle_payment_event(event, orders), retry_after_ms=0
    )
    consumer.create_group()
    return consumer


def pending(redis_client, stream) -> int:
    return redis_client.xpending(stream, "test-group")["pending"]


def is_recorded(order_id) -> bool:
    with SessionLocal() as session:
        return AdminService(session).is_recorded(order_id)


def a_paid_order():
    return paid_order(order_item(f"test-{uuid4()}", 1, 1000, 1000))


def test_order_paid_records_the_sale(redis_client, stream, recorded):
    order = a_paid_order()
    recorded.append(order.id)
    publish(redis_client, stream, paid_event(order.id))
    consumer_for(redis_client, stream, FakeOrders(order)).poll(block_ms=100)

    assert is_recorded(order.id)
    assert pending(redis_client, stream) == 0


def test_payment_failed_is_not_a_sale(redis_client, stream, recorded):
    order = a_paid_order()
    recorded.append(order.id)
    orders = FakeOrders(order)
    publish(redis_client, stream, paid_event(order.id, "payment.failed"))
    consumer_for(redis_client, stream, orders).poll(block_ms=100)

    assert not is_recorded(order.id)
    assert orders.calls == 0  # l'Order Service n'est même pas appelé
    assert pending(redis_client, stream) == 0


def test_duplicate_event_is_counted_once(redis_client, stream, recorded):
    order = a_paid_order()
    recorded.append(order.id)
    orders = FakeOrders(order)
    event = paid_event(order.id)
    publish(redis_client, stream, event)
    publish(redis_client, stream, event)
    consumer = consumer_for(redis_client, stream, orders)
    consumer.poll(block_ms=100)
    consumer.poll(block_ms=100)

    assert orders.calls == 1  # le doublon est reconnu sans rappeler l'Order Service
    with SessionLocal() as session:
        product_id = order.items[0].base_product.base_product_id
        assert AdminService(session).sales_by_product([product_id])[product_id].sold_quantity == 1


def test_event_is_retried_while_the_order_service_is_down(redis_client, stream, recorded):
    order = a_paid_order()
    recorded.append(order.id)
    orders = FakeOrders(order)
    orders.available = False
    publish(redis_client, stream, paid_event(order.id))
    consumer = consumer_for(redis_client, stream, orders)

    consumer.poll(block_ms=100)
    assert not is_recorded(order.id)
    assert pending(redis_client, stream) == 1  # pas confirmé : il sera repris

    orders.available = True
    consumer.poll(block_ms=100)  # XAUTOCLAIM reprend l'événement
    assert is_recorded(order.id)
    assert pending(redis_client, stream) == 0


@pytest.mark.parametrize("event", [paid_event(str(uuid4())), {"event_type": "order.paid"}])
def test_unknown_order_or_unreadable_event_goes_to_dead_letter(redis_client, stream, event):
    publish(redis_client, stream, event)
    consumer_for(redis_client, stream, FakeOrders()).poll(block_ms=100)

    assert pending(redis_client, stream) == 0
    sources = [e["source"].split("/")[0] for _, e in redis_client.xrange(DEAD_LETTER_STREAM)]
    assert stream in sources
