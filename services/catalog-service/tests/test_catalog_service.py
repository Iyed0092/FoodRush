"""Tests de CatalogService avec la VRAIE base PostgreSQL (lancés dans le conteneur)."""

import pytest
from sqlalchemy import func, select

from app.catalog_service import CatalogService
from app.database import SessionLocal
from app.demo_data import BEVERAGES, DEMO_PRODUCTS, EXTRAS, SAUCES
from app.models import BeverageRow, ExtraRow, IngredientRow, ProductRow, SauceRow, product_sauces
from app.schemas import Category
from app.seed import init_database


def list_products(category: Category):
    with SessionLocal() as session:
        return CatalogService(session).list_products_by_category(category)


def get_details(product_id: str):
    with SessionLocal() as session:
        return CatalogService(session).get_product_details(product_id)


def test_burger_category_returns_only_the_burgers():
    names = {product.name for product in list_products(Category.BURGER)}
    assert names == {"Chicken Burger", "Beef Burger", "Veggie Burger", "Bacon BBQ Burger"}


@pytest.mark.parametrize("category", list(Category))
def test_each_category_returns_its_own_products(category):
    products = list_products(category)
    assert len(products) >= 3
    assert all(product.category is category for product in products)
    assert all(len(product.ingredients) > 0 for product in products)


def test_product_details_contain_recipe_and_allowed_options():
    details = get_details("chicken-burger")

    assert [item.id for item in details.product.ingredients] == ["bread", "chicken", "tomato", "lettuce", "mayonnaise"]
    removable = {item.id for item in details.product.ingredients if item.removable}
    assert removable == {"tomato", "lettuce", "mayonnaise"}

    cheddar = next(extra for extra in details.extras if extra.id == "cheddar")
    assert (cheddar.quantity, cheddar.unit) == (30, "g")
    assert "algerian" in {sauce.id for sauce in details.sauces}
    assert len(details.beverages) == len(BEVERAGES)


def test_options_depend_on_the_product():
    burger = get_details("chicken-burger")
    veggie_pizza = get_details("vegetarian-pizza")

    # La sauce chocolat est réservée aux desserts, le jambon n'est pas proposé sur la pizza végétarienne.
    assert "chocolate-sauce" not in {sauce.id for sauce in burger.sauces}
    assert "ham" not in {extra.id for extra in veggie_pizza.extras}


def test_unknown_product_returns_none():
    assert get_details("does-not-exist") is None


def count(table) -> int:
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(table))


def test_running_the_seed_twice_creates_no_duplicates():
    init_database()
    init_database()
    assert count(ProductRow) == len(DEMO_PRODUCTS)
    assert count(IngredientRow) == sum(len(demo.product.ingredients) for demo in DEMO_PRODUCTS)
    assert count(SauceRow) == len(SAUCES)
    assert count(ExtraRow) == len(EXTRAS)
    assert count(BeverageRow) == len(BEVERAGES)
    assert count(product_sauces) == sum(len(demo.sauce_ids) for demo in DEMO_PRODUCTS)


def test_seed_never_overwrites_a_modified_price():
    with SessionLocal() as session:
        session.get(SauceRow, "mayonnaise").price_cents = 45
        session.commit()
    try:
        init_database()
        with SessionLocal() as session:
            assert session.get(SauceRow, "mayonnaise").price_cents == 45
    finally:
        with SessionLocal() as session:
            session.get(SauceRow, "mayonnaise").price_cents = 30
            session.commit()
