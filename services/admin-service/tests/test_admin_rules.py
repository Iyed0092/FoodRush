"""Règles de calcul et de tri, sans base de données ni réseau."""

import pytest
from conftest import order_item

from app.admin_service import sort_products, to_sale_line, unit_cost
from app.grpc_server import from_proto_sort
from app.generated import admin_pb2
from app.schemas import ItemType, ProductSort, ProductStats, margin_percent

COSTS = {("product", "chicken-burger"): 255, ("extra", "cheddar"): 25, ("sauce", "mayonnaise"): 6, ("beverage", "cola"): 55}


def test_cost_of_a_fully_customized_product():
    # 2 × Chicken Burger, Cheddar × 2, Mayonnaise × 2, 1 Cola : 1 360 c par burger, 2 720 c payés
    item = order_item(
        "chicken-burger", 2, 850, 2720,
        extras=[("cheddar", 2, 100)], sauces=[("mayonnaise", 2, 30)], beverage=("cola", 1, 250),
    )
    line = to_sale_line(item, COSTS)

    assert (line.product_id, line.quantity, line.revenue_cents) == ("chicken-burger", 2, 2720)
    assert line.cost_cents == (255 + 2 * 25 + 2 * 6 + 55) * 2  # 744


def test_product_without_options_costs_its_recipe():
    line = to_sale_line(order_item("chicken-burger", 3, 850, 2550), COSTS)
    assert (line.cost_cents, line.revenue_cents) == (3 * 255, 2550)


def test_unknown_item_is_estimated_from_its_price():
    # Nouveau produit du Catalogue sans coût renseigné : 35 % de son prix de vente.
    assert unit_cost(COSTS, ItemType.PRODUCT, "new-burger", 1000) == 350
    assert unit_cost(COSTS, ItemType.EXTRA, "cheddar", 100) == 25


def test_margin_is_profit_over_revenue():
    assert margin_percent(profit_cents=1976, revenue_cents=2720) == 72.6
    assert margin_percent(profit_cents=0, revenue_cents=0) == 0.0  # jamais vendu


def stats(name, price, sold=0, revenue=0, cost=0):
    return ProductStats(
        product_id=name.lower(), name=name, category="BURGER", image_url="", base_price_cents=price,
        sold_quantity=sold, revenue_cents=revenue, cost_cents=cost,
    )


PRODUCTS = [
    stats("Beef Burger", 950, sold=3, revenue=2850, cost=990),   # bénéfice 1 860, marge 65,3 %
    stats("Bánh mì", 850, sold=5, revenue=4250, cost=1200),      # bénéfice 3 050, marge 71,8 %
    stats("Tiramisu", 450, sold=1, revenue=450, cost=120),       # bénéfice 330, marge 73,3 %
    stats("Wrap", 750),                                          # jamais vendu
]


@pytest.mark.parametrize(
    ("sort", "expected"),
    [
        (ProductSort.MOST_SOLD, ["Bánh mì", "Beef Burger", "Tiramisu", "Wrap"]),
        (ProductSort.NAME, ["Bánh mì", "Beef Burger", "Tiramisu", "Wrap"]),  # sans accent : "banh" < "beef"
        (ProductSort.PRICE_DESC, ["Beef Burger", "Bánh mì", "Wrap", "Tiramisu"]),
        (ProductSort.PRICE_ASC, ["Tiramisu", "Wrap", "Bánh mì", "Beef Burger"]),
        (ProductSort.MOST_PROFIT, ["Bánh mì", "Beef Burger", "Tiramisu", "Wrap"]),
        (ProductSort.MOST_REVENUE, ["Bánh mì", "Beef Burger", "Tiramisu", "Wrap"]),
        (ProductSort.BEST_MARGIN, ["Tiramisu", "Bánh mì", "Beef Burger", "Wrap"]),
    ],
)
def test_sort_orders(sort, expected):
    assert [p.name for p in sort_products(PRODUCTS, sort)] == expected


def test_unsold_products_come_last_by_margin_even_with_a_zero_margin_product_sold():
    sold_at_cost = stats("Sold at cost", 500, sold=1, revenue=500, cost=500)  # marge 0 %, mais vendu
    names = [p.name for p in sort_products([stats("Never sold", 500), sold_at_cost], ProductSort.BEST_MARGIN)]
    assert names == ["Sold at cost", "Never sold"]


def test_unspecified_sort_means_most_sold_and_unknown_sort_is_rejected():
    assert from_proto_sort(admin_pb2.PRODUCT_SORT_UNSPECIFIED) == ProductSort.MOST_SOLD
    assert from_proto_sort(admin_pb2.PRICE_ASC) == ProductSort.PRICE_ASC
    with pytest.raises(ValueError):
        from_proto_sort(99)
