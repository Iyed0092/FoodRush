"""Création, enregistrement et relecture des commandes dans la VRAIE base PostgreSQL de l'Order Service.
Le Catalogue est simulé (FakeCatalog) pour pouvoir changer ses prix pendant le test."""

import pytest
from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import OrderRow
from app.order_service import InvalidOrderError, OrderService
from app.schemas import ItemRequest, OptionChoice, OrderStatus

SPICY_BURGER = ItemRequest(
    base_product_id="chicken-burger",
    quantity=2,
    removed_ingredient_ids=["lettuce"],
    extras=[OptionChoice(id="cheddar", quantity=1)],
    sauces=[OptionChoice(id="algerian", quantity=2), OptionChoice(id="mayonnaise", quantity=1)],
    beverage=OptionChoice(id="cola", quantity=1),
)
PLAIN_BURGER = ItemRequest(base_product_id="chicken-burger", quantity=1)
BURGER_WITH_MAYO = ItemRequest(
    base_product_id="chicken-burger", quantity=1, sauces=[OptionChoice(id="mayonnaise", quantity=1)]
)


def create_order(catalog, created_order_ids, items):
    with SessionLocal() as session:
        order = OrderService(session, catalog).create_order(items)
    created_order_ids.append(order.id)
    return order


def read_order(order_id):
    with SessionLocal() as session:
        return OrderService(session, catalog=None).get_order(order_id)


def test_order_with_several_customized_products_is_persisted(catalog, created_order_ids):
    order = create_order(catalog, created_order_ids, [SPICY_BURGER, PLAIN_BURGER])

    # (850 + 100 + 2×50 + 30 + 250) × 2  +  850
    assert order.total_price_cents == 2660 + 850
    assert order.status is OrderStatus.AWAITING_PAYMENT

    # Tout est relu à l'identique : lignes, ingrédients retirés, options, prix figés, date.
    assert read_order(order.id) == order


def test_historical_prices_survive_a_catalogue_price_change(catalog, created_order_ids):
    first = create_order(catalog, created_order_ids, [BURGER_WITH_MAYO])

    catalog.products["chicken-burger"].sauces[0].price_cents = 50  # la mayonnaise passe de 0,30 € à 0,50 €

    second = create_order(catalog, created_order_ids, [BURGER_WITH_MAYO])

    assert read_order(first.id).items[0].sauces[0].unit_price_cents == 30
    assert read_order(first.id).total_price_cents == 880
    assert read_order(second.id).items[0].sauces[0].unit_price_cents == 50
    assert read_order(second.id).total_price_cents == 900


def count_orders() -> int:
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(OrderRow))


def test_an_invalid_line_rejects_the_whole_order(catalog):
    before = count_orders()
    invalid = ItemRequest(base_product_id="chicken-burger", quantity=1, removed_ingredient_ids=["bread"])
    with pytest.raises(InvalidOrderError):
        with SessionLocal() as session:
            OrderService(session, catalog).create_order([PLAIN_BURGER, invalid])
    assert count_orders() == before  # rien n'a été enregistré


def test_empty_order_is_rejected(catalog):
    with pytest.raises(InvalidOrderError, match="vide"):
        with SessionLocal() as session:
            OrderService(session, catalog).create_order([])


def test_unknown_order_returns_none():
    assert read_order("00000000-0000-0000-0000-000000000000") is None
