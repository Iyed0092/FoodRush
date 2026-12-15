"""Tests de bout en bout avec les VRAIS services (lancés dans le conteneur order-service) :
test -> Order Service (gRPC) -> Catalog Service (gRPC) -> bases PostgreSQL."""

import os
import time

import grpc
import pytest

from app.catalog_client import CatalogClient
from app.event_bus import connect, publish
from app.events import PAYMENTS_STREAM
from app.generated import order_pb2, order_pb2_grpc


@pytest.fixture
def stub():
    address = os.getenv("ORDER_GRPC_ADDRESS", "localhost:50052")
    with grpc.insecure_channel(address) as channel:
        yield order_pb2_grpc.OrderServiceStub(channel)


def test_order_service_reads_the_real_catalogue_through_grpc():
    catalog = CatalogClient()
    burger = catalog.get_product("chicken-burger")

    assert burger.product.name == "Chicken Burger"
    assert "cheddar" in [extra.id for extra in burger.extras]
    assert catalog.get_product("does-not-exist") is None


def test_create_and_get_an_order_through_grpc(stub, created_order_ids):
    # Prix attendus : lus dans le vrai Catalogue, comme le fait l'Order Service.
    burger = CatalogClient().get_product("chicken-burger")
    price = {option.id: option.price_cents for option in [*burger.extras, *burger.sauces, *burger.beverages]}
    expected_unit = burger.product.base_price_cents + 2 * price["cheddar"] + price["algerian"] + price["cola"]
    tacos_price = CatalogClient().get_product("tacos-chicken").product.base_price_cents

    request = order_pb2.CreateOrderRequest(items=[
        order_pb2.OrderItemRequest(
            base_product_id="chicken-burger",
            quantity=3,
            removed_ingredient_ids=["tomato"],
            extras=[order_pb2.OptionChoice(id="cheddar", quantity=2)],
            sauces=[order_pb2.OptionChoice(id="algerian", quantity=1)],
            beverage=order_pb2.OptionChoice(id="cola", quantity=1),
        ),
        order_pb2.OrderItemRequest(base_product_id="tacos-chicken", quantity=1),
    ])
    created = stub.CreateOrder(request, timeout=5).order
    created_order_ids.append(created.id)

    assert created.items[0].total_price_cents == expected_unit * 3
    assert created.total_price_cents == expected_unit * 3 + tacos_price
    assert created.status == order_pb2.AWAITING_PAYMENT
    assert not created.items[1].HasField("beverage")

    fetched = stub.GetOrder(order_pb2.GetOrderRequest(order_id=created.id), timeout=5).order
    assert fetched == created


def test_order_is_not_paid_without_a_card(stub, created_order_ids):
    """La commande attend le client : l'événement order.created ne suffit plus à la payer."""
    request = order_pb2.CreateOrderRequest(
        items=[order_pb2.OrderItemRequest(base_product_id="chicken-burger", quantity=1)]
    )
    order = stub.CreateOrder(request, timeout=5).order
    created_order_ids.append(order.id)

    time.sleep(3)  # laisse le temps à l'événement de circuler
    fetched = stub.GetOrder(order_pb2.GetOrderRequest(order_id=order.id), timeout=5).order
    assert fetched.status == order_pb2.AWAITING_PAYMENT


def test_order_follows_the_payment_events(stub, created_order_ids):
    """Refus puis nouvel essai réussi, annoncés sur le VRAI stream lu par le service."""
    request = order_pb2.CreateOrderRequest(
        items=[order_pb2.OrderItemRequest(base_product_id="chicken-burger", quantity=1)]
    )
    order = stub.CreateOrder(request, timeout=5).order
    created_order_ids.append(order.id)

    for event_type, status in [("payment.failed", order_pb2.PAYMENT_FAILED), ("order.paid", order_pb2.PAID)]:
        publish(connect(), PAYMENTS_STREAM, {"event_id": event_type, "event_type": event_type, "order_id": order.id})
        deadline = time.monotonic() + 15
        while order.status != status and time.monotonic() < deadline:
            time.sleep(0.2)
            order = stub.GetOrder(order_pb2.GetOrderRequest(order_id=order.id), timeout=5).order
        assert order.status == status


def test_non_removable_ingredient_returns_invalid_argument(stub):
    request = order_pb2.CreateOrderRequest(items=[
        order_pb2.OrderItemRequest(base_product_id="chicken-burger", quantity=1, removed_ingredient_ids=["bread"]),
    ])
    with pytest.raises(grpc.RpcError) as error:
        stub.CreateOrder(request, timeout=5)
    assert error.value.code() == grpc.StatusCode.INVALID_ARGUMENT
    assert "ne peut pas être retiré" in error.value.details()


def test_zero_quantity_returns_invalid_argument(stub):
    request = order_pb2.CreateOrderRequest(items=[order_pb2.OrderItemRequest(base_product_id="chicken-burger")])
    with pytest.raises(grpc.RpcError) as error:
        stub.CreateOrder(request, timeout=5)
    assert error.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_unknown_order_returns_not_found(stub):
    with pytest.raises(grpc.RpcError) as error:
        stub.GetOrder(order_pb2.GetOrderRequest(order_id="nope"), timeout=5)
    assert error.value.code() == grpc.StatusCode.NOT_FOUND
