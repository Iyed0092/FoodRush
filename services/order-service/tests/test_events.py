"""Événements de l'Order Service, avec les VRAIS Redis et PostgreSQL (Catalogue simulé)."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
import redis

from app.database import SessionLocal
from app.event_bus import InvalidEventError, connect
from app.events import handle_payment_event, publish_pending_events, to_event
from app.models import OrderRow, OutboxEventRow
from app.order_service import OrderService
from app.schemas import ItemRequest, OrderStatus

CREATED_AT = datetime(2026, 12, 14, 9, tzinfo=timezone.utc)
BURGER = ItemRequest(base_product_id="chicken-burger", quantity=2)


@pytest.fixture
def pending_order(created_order_ids):
    """Commande en attente, SANS événement à publier : le vrai Payment Service ne la connaît pas."""
    order_id = str(uuid4())
    created_order_ids.append(order_id)
    with SessionLocal() as session:
        session.add(
            OrderRow(id=order_id, status="AWAITING_PAYMENT", total_price_cents=1700, created_at=CREATED_AT)
        )
        session.commit()
    return order_id


def payment_event(order_id, event_type):
    return {"event_id": str(uuid4()), "event_type": event_type, "order_id": order_id, "amount_cents": "1700"}


def status_of(order_id):
    with SessionLocal() as session:
        return OrderService(session, catalog=None).get_order(order_id).status


def test_order_and_event_are_saved_together(catalog, created_order_ids):
    with SessionLocal() as session:
        order = OrderService(session, catalog).create_order([BURGER])
        created_order_ids.append(order.id)
        row = session.query(OutboxEventRow).filter_by(order_id=order.id).one()
        event = to_event(row)

    assert event["event_type"] == "order.created"
    assert event["amount_cents"] == str(order.total_price_cents)
    assert event["occurred_at"] == order.created_at.isoformat()


def test_events_stay_pending_while_redis_is_down(catalog, created_order_ids, monkeypatch):
    """La commande est acceptée sans Redis, et son événement n'est pas perdu."""
    stream = f"test.{uuid4()}"
    with SessionLocal() as session:
        row = OutboxEventRow(
            id=str(uuid4()), event_type="order.created", order_id=str(uuid4()),
            amount_cents=1700, occurred_at=CREATED_AT,
        )
        # Le verrou (ligne non validée) empêche le service réel de publier cet événement de test :
        # on travaille donc dans une seule session, partagée avec la fonction testée.
        session.add(row)
        session.flush()
        monkeypatch.setattr("app.events.SessionLocal", lambda: SharedSession(session))

        class RedisDown:
            def xadd(self, *args, **kwargs):
                raise redis.ConnectionError("arrêté")

        with pytest.raises(redis.ConnectionError):
            publish_pending_events(RedisDown(), stream)
        assert row.published_at is None

        client = connect()
        try:
            assert publish_pending_events(client, stream) >= 1
            assert row.id in [event["event_id"] for _, event in client.xrange(stream)]
            assert row.published_at is not None
        finally:
            client.delete(stream)
            session.rollback()


class SharedSession:
    """Session déjà ouverte : ni validée ni fermée par la fonction testée."""

    def __init__(self, session):
        self.session = session

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return False

    def scalars(self, statement):
        return self.session.scalars(statement)

    def commit(self):
        self.session.flush()


@pytest.mark.parametrize(
    "event_type, status", [("order.paid", OrderStatus.PAID), ("payment.failed", OrderStatus.PAYMENT_FAILED)]
)
def test_payment_event_updates_the_order(pending_order, event_type, status):
    handle_payment_event(payment_event(pending_order, event_type))
    assert status_of(pending_order) is status


def test_a_refused_order_can_still_be_paid(pending_order):
    handle_payment_event(payment_event(pending_order, "payment.failed"))
    handle_payment_event(payment_event(pending_order, "order.paid"))
    assert status_of(pending_order) is OrderStatus.PAID


def test_a_paid_order_never_changes_again(pending_order):
    handle_payment_event(payment_event(pending_order, "order.paid"))
    handle_payment_event(payment_event(pending_order, "order.paid"))  # doublon
    handle_payment_event(payment_event(pending_order, "payment.failed"))
    assert status_of(pending_order) is OrderStatus.PAID


def test_event_for_an_unknown_order_is_ignored():
    handle_payment_event(payment_event(str(uuid4()), "order.paid"))


def test_unreadable_event_is_rejected():
    with pytest.raises(InvalidEventError):
        handle_payment_event({"event_type": "order.refunded"})
