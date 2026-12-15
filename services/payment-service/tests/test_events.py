"""Consommation de order.created et publication du résultat, avec les VRAIS Redis et PostgreSQL."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
import redis
from conftest import order_created
from test_payments_db import count_payments, event_types, read

from app.database import SessionLocal
from app.event_bus import DEAD_LETTER_STREAM, StreamConsumer, publish
from app.events import handle_order_created, publish_pending_events
from app.models import OutboxEventRow
from app.schemas import PaymentStatus


@pytest.fixture
def stream(make_stream):
    return make_stream()


def consumer_for(redis_client, stream, handler=handle_order_created):
    consumer = StreamConsumer(redis_client, stream, "test-group", handler, retry_after_ms=0)
    consumer.create_group()
    return consumer


def published(redis_client, stream):
    return [event for _, event in redis_client.xrange(stream)]


def pending(redis_client, stream) -> int:
    return redis_client.xpending(stream, "test-group")["pending"]


def test_order_created_prepares_a_payment_without_processing_it(redis_client, stream, order_id):
    publish(redis_client, stream, order_created(order_id, 5530))
    consumer_for(redis_client, stream).poll(block_ms=100)

    payment = read(order_id)
    assert (payment.status, payment.amount_cents) == (PaymentStatus.PENDING, 5530)
    assert event_types(order_id) == []  # aucun résultat tant que le client n'a pas payé
    assert pending(redis_client, stream) == 0


def test_duplicate_event_creates_only_one_payment(redis_client, stream, order_id):
    event = order_created(order_id, 1000)
    publish(redis_client, stream, event)
    publish(redis_client, stream, event)
    consumer = consumer_for(redis_client, stream)
    consumer.poll(block_ms=100)
    consumer.poll(block_ms=100)

    assert count_payments(order_id) == 1
    assert pending(redis_client, stream) == 0


def test_event_is_retried_after_a_failure(redis_client, stream, order_id):
    publish(redis_client, stream, order_created(order_id, 1000))

    def broken(event):
        raise RuntimeError("base en panne")

    consumer_for(redis_client, stream, broken).poll(block_ms=100)
    assert pending(redis_client, stream) == 1  # pas de XACK : l'événement n'est pas perdu
    assert count_payments(order_id) == 0

    consumer_for(redis_client, stream).poll(block_ms=100)
    assert pending(redis_client, stream) == 0
    assert count_payments(order_id) == 1


def test_unreadable_event_goes_to_the_dead_letter_stream(redis_client, stream):
    publish(redis_client, stream, {"event_type": "order.created", "amount_cents": "abc"})
    consumer_for(redis_client, stream).poll(block_ms=100)

    assert pending(redis_client, stream) == 0
    sources = [event["source"] for event in published(redis_client, DEAD_LETTER_STREAM)]
    assert any(source.startswith(stream) for source in sources)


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


def test_results_stay_pending_while_redis_is_down(redis_client, stream, monkeypatch):
    class RedisDown:
        def xadd(self, *args, **kwargs):
            raise redis.ConnectionError("arrêté")

    with SessionLocal() as session:
        # Ligne non validée : le service en cours d'exécution ne la voit pas et ne la publie pas.
        row = OutboxEventRow(
            id=str(uuid4()), event_type="payment.failed", order_id=str(uuid4()), amount_cents=850,
            reason="Carte refusée par la banque.", occurred_at=datetime.now(timezone.utc),
        )
        session.add(row)
        session.flush()
        monkeypatch.setattr("app.events.SessionLocal", lambda: SharedSession(session))

        with pytest.raises(redis.ConnectionError):
            publish_pending_events(RedisDown(), stream)
        assert row.published_at is None

        assert publish_pending_events(redis_client, stream) >= 1
        [event] = [event for event in published(redis_client, stream) if event["event_id"] == row.id]
        assert set(event) == {"event_id", "event_type", "order_id", "amount_cents", "occurred_at", "reason"}
        session.rollback()
