"""Appels gRPC réels : le serveur de l'Admin Service (démarré par le conteneur)
et le VRAI Catalog Service."""

import grpc
import pytest
from conftest import order_item, paid_order
from test_sales_db import PAID_AT

from app.admin_service import AdminService, name_key
from app.clients import CatalogClient
from app.database import SessionLocal
from app.generated import admin_pb2, admin_pb2_grpc, catalog_pb2
from app.models import UnitCostRow


@pytest.fixture(scope="module")
def stub():
    return admin_pb2_grpc.AdminServiceStub(grpc.insecure_channel("localhost:50054"))


def list_stats(stub, category=catalog_pb2.CATEGORY_UNSPECIFIED, sort=admin_pb2.PRODUCT_SORT_UNSPECIFIED):
    return stub.ListProductStats(admin_pb2.ListProductStatsRequest(category=category, sort=sort))


def test_whole_menu_with_images_and_consistent_totals(stub):
    response = list_stats(stub)

    assert len(response.products) == 29
    assert all(p.image_url.startswith("/images/products/") and p.name for p in response.products)
    assert response.totals.revenue_cents == sum(p.revenue_cents for p in response.products)
    assert response.totals.profit_cents == sum(p.profit_cents for p in response.products)
    assert all(p.profit_cents == p.revenue_cents - p.cost_cents for p in response.products)


def test_category_filter_returns_only_that_category(stub):
    products = list_stats(stub, category=catalog_pb2.PIZZA).products
    assert len(products) == 4
    assert {p.category for p in products} == {catalog_pb2.PIZZA}


@pytest.mark.parametrize(
    ("sort", "key", "reverse"),
    [
        (admin_pb2.MOST_SOLD, lambda p: p.sold_quantity, True),
        (admin_pb2.NAME, lambda p: name_key(p.name), False),
        (admin_pb2.PRICE_DESC, lambda p: p.base_price_cents, True),
        (admin_pb2.PRICE_ASC, lambda p: p.base_price_cents, False),
        (admin_pb2.MOST_PROFIT, lambda p: p.profit_cents, True),
        (admin_pb2.MOST_REVENUE, lambda p: p.revenue_cents, True),
    ],
)
def test_products_are_sorted_by_the_server(stub, sort, key, reverse):
    values = [key(p) for p in list_stats(stub, sort=sort).products]
    assert values == sorted(values, reverse=reverse)


def test_unknown_sort_returns_invalid_argument(stub):
    with pytest.raises(grpc.RpcError) as error:
        list_stats(stub, sort=99)
    assert error.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_a_recorded_sale_appears_in_the_stats(stub, recorded):
    def tiramisu():
        return next(p for p in list_stats(stub, category=catalog_pb2.DESSERT).products if p.product_id == "tiramisu")

    before = tiramisu()
    order = paid_order(order_item("tiramisu", 3, 450, 1350))
    recorded.append(order.id)
    with SessionLocal() as session:
        AdminService(session).record_paid_order(order, PAID_AT)

    after = tiramisu()
    assert after.sold_quantity - before.sold_quantity == 3
    assert after.revenue_cents - before.revenue_cents == 1350
    assert after.cost_cents - before.cost_cents == 3 * 120


def test_every_item_of_the_real_catalogue_has_a_cost():
    catalog = CatalogClient()  # adresse lue dans CATALOG_GRPC_ADDRESS
    with SessionLocal() as session:
        known = set(session.query(UnitCostRow.item_type, UnitCostRow.item_id).all())

    for product in catalog.list_products():
        details = catalog.get_product(product.id)
        assert ("product", product.id) in known
        assert {("extra", e.id) for e in details.extras} <= known
        assert {("sauce", s.id) for s in details.sauces} <= known
        assert {("beverage", b.id) for b in details.beverages} <= known
