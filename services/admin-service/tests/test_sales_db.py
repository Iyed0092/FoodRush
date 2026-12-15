"""Enregistrement des ventes et statistiques, avec la VRAIE base de l'Admin Service.

Les produits des tests ont des identifiants inventés ("test-..."), sans coût en base :
les vraies ventes de la base ne faussent donc pas les résultats attendus.
"""

from datetime import datetime, timezone
from uuid import uuid4

from conftest import order_item, paid_order

from app.admin_service import AdminService
from app.database import SessionLocal
from app.generated import catalog_pb2
from app.models import SaleLineRow, UnitCostRow
from app.schemas import ProductSort
from app.seed import insert_missing_costs

PAID_AT = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)


def new_product_id() -> str:
    return f"test-{uuid4()}"


def record(order) -> bool:
    with SessionLocal() as session:
        return AdminService(session).record_paid_order(order, PAID_AT)


def catalog_product(product_id, name, price) -> catalog_pb2.Product:
    return catalog_pb2.Product(
        id=product_id, name=name, category=catalog_pb2.BURGER, base_price_cents=price, image_url=f"/{product_id}.jpg"
    )


def test_a_paid_order_is_recorded_with_revenue_and_costs(recorded):
    product_id = new_product_id()
    # Produit sans coût connu (35 % de 1 000 = 350) + 2 cheddars (coût connu : 25)
    order = paid_order(order_item(product_id, 2, 1000, 2400, extras=[("cheddar", 2, 100)]))
    recorded.append(order.id)

    assert record(order) is True
    with SessionLocal() as session:
        sales = AdminService(session).sales_by_product([product_id])[product_id]
    assert (sales.sold_quantity, sales.revenue_cents, sales.cost_cents) == (2, 2400, (350 + 2 * 25) * 2)


def test_the_same_paid_order_is_counted_once(recorded):
    product_id = new_product_id()
    order = paid_order(order_item(product_id, 1, 1000, 1000))
    recorded.append(order.id)

    assert record(order) is True
    assert record(order) is False  # événement reçu deux fois
    with SessionLocal() as session:
        assert AdminService(session).sales_by_product([product_id])[product_id].sold_quantity == 1


def test_stats_combine_catalogue_products_and_sales(recorded):
    sold_id, unsold_id = new_product_id(), new_product_id()
    first = paid_order(order_item(sold_id, 2, 1000, 2000), order_item(sold_id, 1, 1000, 1300))
    second = paid_order(order_item(sold_id, 1, 1000, 1000))
    recorded.extend([first.id, second.id])
    record(first)
    record(second)

    products = [catalog_product(unsold_id, "Jamais vendu", 500), catalog_product(sold_id, "Vendu", 1000)]
    with SessionLocal() as session:
        stats, totals = AdminService(session).product_stats(products, ProductSort.MOST_SOLD)

    assert [p.name for p in stats] == ["Vendu", "Jamais vendu"]
    sold = stats[0]
    assert (sold.sold_quantity, sold.revenue_cents, sold.cost_cents) == (4, 4300, 4 * 350)
    assert (sold.profit_cents, sold.margin_percent) == (2900, 67.4)
    assert (sold.image_url, sold.category, sold.base_price_cents) == (f"/{sold_id}.jpg", "BURGER", 1000)
    assert (stats[1].sold_quantity, stats[1].revenue_cents) == (0, 0)
    assert (totals.paid_orders, totals.sold_quantity, totals.revenue_cents, totals.profit_cents) == (2, 4, 4300, 2900)


def test_past_sales_keep_their_cost_when_a_cost_changes(recorded):
    order = paid_order(order_item("tiramisu", 1, 450, 450))
    recorded.append(order.id)
    with SessionLocal() as session:
        cost = session.get(UnitCostRow, ("product", "tiramisu"))
        original = cost.cost_cents
        record(order)
        try:
            cost.cost_cents = original + 100  # le gérant change le coût APRÈS la vente
            session.commit()
            line = session.get(SaleLineRow, (order.id, 0))
            assert line.cost_cents == original
        finally:
            cost.cost_cents = original
            session.commit()


def test_seed_adds_nothing_twice_and_never_overwrites_a_cost():
    with SessionLocal() as session:
        cost = session.get(UnitCostRow, ("extra", "cheddar"))
        original = cost.cost_cents
        cost.cost_cents = original + 7
        session.commit()
        try:
            assert insert_missing_costs(session) == 0
            session.refresh(cost)
            assert cost.cost_cents == original + 7
        finally:
            cost.cost_cents = original
            session.commit()
