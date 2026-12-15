"""Outils partagés par les tests du Payment Service."""

from uuid import uuid4

import pytest

from app.database import SessionLocal
from app.card import validate_card
from app.event_bus import DEAD_LETTER_STREAM, connect
from app.models import OutboxEventRow, PaymentRow


@pytest.fixture
def order_id():
    """Identifiant de commande inventé ; son paiement éventuel est supprimé à la fin du test."""
    order_id = str(uuid4())
    yield order_id
    with SessionLocal() as session:
        session.query(OutboxEventRow).filter_by(order_id=order_id).delete()
        payment = session.query(PaymentRow).filter_by(order_id=order_id).one_or_none()
        if payment is not None:
            session.delete(payment)  # les tentatives suivent (cascade)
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


def order_created(order_id: str, amount_cents: int) -> dict[str, str]:
    return {
        "event_id": str(uuid4()),
        "event_type": "order.created",
        "order_id": order_id,
        "amount_cents": str(amount_cents),
        "occurred_at": "2026-12-14T09:00:00+00:00",
    }


ACCEPTED_NUMBER = "4242 4242 4242 4242"
REFUSED_NUMBER = "4000 0000 0000 0002"


def card_fields(**changes) -> dict:
    """Saisie valide, dont un test peut changer un champ."""
    return {
        "holder": "Camille Martin", "number": ACCEPTED_NUMBER, "expiry_month": 12, "expiry_year": 2035, "cvv": "987",
    } | changes


def make_card(**changes):
    return validate_card(**card_fields(**changes))
