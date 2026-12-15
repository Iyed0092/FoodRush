"""Paiements, tentatives et événements à publier dans la VRAIE base PostgreSQL du Payment Service."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import REFUSED_NUMBER, make_card
from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import OutboxEventRow, PaymentRow
from app.payment_service import (
    PAYMENT_LIMIT_CENTS,
    PaymentNotFoundError,
    PaymentNotPendingError,
    PaymentService,
)
from app.schemas import PaymentStatus


def create(order_id, amount_cents=1000):
    with SessionLocal() as session:
        return PaymentService(session).create_payment(order_id, amount_cents)


def submit(order_id, **card):
    with SessionLocal() as session:
        return PaymentService(session).submit_payment(order_id, make_card(**card))


def read(order_id):
    with SessionLocal() as session:
        return PaymentService(session).get_payment_by_order(order_id)


def count_payments(order_id) -> int:
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(PaymentRow).where(PaymentRow.order_id == order_id))


def event_types(order_id) -> list[str]:
    with SessionLocal() as session:
        return list(session.scalars(
            select(OutboxEventRow.event_type)
            .where(OutboxEventRow.order_id == order_id)
            .order_by(OutboxEventRow.occurred_at)
        ))


def test_new_payment_waits_for_the_customer(order_id):
    assert create(order_id, 5530)
    payment = read(order_id)
    assert (payment.status, payment.amount_cents, payment.card_last4) == (PaymentStatus.PENDING, 5530, "")
    assert event_types(order_id) == []


def test_creating_twice_keeps_one_payment(order_id):
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(lambda _: create(order_id), range(8))) == 1
    assert count_payments(order_id) == 1


def test_accepted_card_settles_the_payment(order_id):
    create(order_id)
    payment = submit(order_id)
    assert read(order_id) == payment
    assert payment.status is PaymentStatus.SUCCEEDED
    assert (payment.card_brand, payment.card_last4) == ("Visa", "4242")
    assert event_types(order_id) == ["order.paid"]


def test_customer_can_retry_after_a_refused_card(order_id):
    create(order_id)
    refused = submit(order_id, number=REFUSED_NUMBER)
    assert refused.status is PaymentStatus.PENDING
    assert refused.failure_reason == "Carte refusée par la banque."

    accepted = submit(order_id, number="5555 5555 5555 4444")
    assert accepted.status is PaymentStatus.SUCCEEDED
    assert accepted.failure_reason == ""
    assert accepted.card_brand == "Mastercard"
    assert event_types(order_id) == ["payment.failed", "order.paid"]


def test_amount_above_the_limit_cannot_be_retried(order_id):
    create(order_id, PAYMENT_LIMIT_CENTS + 1)
    assert submit(order_id).status is PaymentStatus.FAILED
    with pytest.raises(PaymentNotPendingError, match="définitivement"):
        submit(order_id)
    assert event_types(order_id) == ["payment.failed"]


def test_double_submission_pays_only_once(order_id):
    create(order_id)

    def try_to_pay(_):
        try:
            return submit(order_id).status
        except PaymentNotPendingError:
            return "refusé"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(try_to_pay, range(8)))
    assert results.count(PaymentStatus.SUCCEEDED) == 1
    assert results.count("refusé") == 7
    assert event_types(order_id) == ["order.paid"]


def test_unknown_order(order_id):
    assert read(order_id) is None
    with pytest.raises(PaymentNotFoundError):
        submit(order_id)
