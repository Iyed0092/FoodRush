"""Tests du service lancé dans le conteneur payment-service :
order.created (Redis) -> paiement PENDING -> SubmitPayment (gRPC) -> résultat (Redis)."""

import os
import time

import grpc
import pytest
from conftest import REFUSED_NUMBER, order_created

from app.event_bus import publish
from app.events import ORDERS_STREAM, PAYMENTS_STREAM
from app.generated import payment_pb2, payment_pb2_grpc


@pytest.fixture
def stub():
    address = os.getenv("PAYMENT_GRPC_ADDRESS", "localhost:50053")
    with grpc.insecure_channel(address) as channel:
        yield payment_pb2_grpc.PaymentServiceStub(channel)


def wait_for(read, expected, seconds=15):
    deadline = time.monotonic() + seconds
    while (value := read()) != expected and time.monotonic() < deadline:
        time.sleep(0.2)
    return value


def status_of(stub, order_id):
    try:
        return stub.GetPaymentByOrder(payment_pb2.GetPaymentByOrderRequest(order_id=order_id), timeout=5).payment.status
    except grpc.RpcError as error:
        return error.code()


def submit(stub, order_id, **changes):
    fields = {
        "order_id": order_id, "card_holder": "Camille Martin", "card_number": "4242 4242 4242 4242",
        "expiry_month": 12, "expiry_year": 2035, "cvv": "987",
    } | changes
    return stub.SubmitPayment(payment_pb2.SubmitPaymentRequest(**fields), timeout=10).payment


@pytest.fixture
def pending_order(stub, redis_client, order_id):
    """Commande à 10 €, annoncée par événement : son paiement attend le client."""
    publish(redis_client, ORDERS_STREAM, order_created(order_id, 1000))
    assert wait_for(lambda: status_of(stub, order_id), payment_pb2.PENDING) == payment_pb2.PENDING
    return order_id


def test_refusal_then_success_are_published(stub, redis_client, pending_order):
    refused = submit(stub, pending_order, card_number=REFUSED_NUMBER)
    assert refused.status == payment_pb2.PENDING
    assert refused.failure_reason == "Carte refusée par la banque."

    accepted = submit(stub, pending_order)
    assert accepted.status == payment_pb2.SUCCEEDED
    assert accepted.amount_cents == 1000
    assert (accepted.card_brand, accepted.card_last4) == ("Visa", "4242")

    def published():
        events = [event for _, event in redis_client.xrevrange(PAYMENTS_STREAM, count=200)]
        return [event["event_type"] for event in reversed(events) if event["order_id"] == pending_order]

    assert wait_for(published, ["payment.failed", "order.paid"]) == ["payment.failed", "order.paid"]


def test_invalid_card_leaves_the_payment_pending(stub, pending_order):
    with pytest.raises(grpc.RpcError) as error:
        submit(stub, pending_order, card_number="4242 4242 4242 4241")
    assert error.value.code() == grpc.StatusCode.INVALID_ARGUMENT
    assert error.value.details() == "Le numéro de carte est invalide."
    assert status_of(stub, pending_order) == payment_pb2.PENDING


def test_paying_twice_returns_failed_precondition(stub, pending_order):
    submit(stub, pending_order)
    with pytest.raises(grpc.RpcError) as error:
        submit(stub, pending_order)
    assert error.value.code() == grpc.StatusCode.FAILED_PRECONDITION


def test_unknown_order_returns_not_found(stub):
    assert status_of(stub, "nope") == grpc.StatusCode.NOT_FOUND
    with pytest.raises(grpc.RpcError) as error:
        submit(stub, "nope")
    assert error.value.code() == grpc.StatusCode.NOT_FOUND
