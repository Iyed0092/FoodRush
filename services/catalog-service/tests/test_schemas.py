"""Tests des schémas Pydantic : pas besoin de base de données."""

import pytest
from pydantic import ValidationError

from app.schemas import BasicProduct, Category, Extra, Sauce


def make_product(**changes) -> dict:
    data = {
        "id": "test-burger",
        "name": "Test Burger",
        "category": "BURGER",
        "base_price_cents": 900,
        "image_url": "/images/products/test.jpg",
    }
    return data | changes


def test_category_is_a_string_enum():
    assert Category("PIZZA") is Category.PIZZA
    assert Category.PIZZA == "PIZZA"


def test_valid_product_is_accepted():
    product = BasicProduct(**make_product())
    assert product.category is Category.BURGER
    assert product.ingredients == []


def test_negative_price_is_rejected():
    with pytest.raises(ValidationError):
        BasicProduct(**make_product(base_price_cents=-100))


def test_unknown_category_is_rejected():
    with pytest.raises(ValidationError):
        BasicProduct(**make_product(category="SUSHI"))


def test_extra_describes_one_standard_portion():
    cheddar = Extra(id="cheddar", name="Cheddar", quantity=30, unit="g", price_cents=100, max_quantity=3)
    assert (cheddar.quantity, cheddar.unit, cheddar.price_cents) == (30, "g", 100)


def test_option_with_unknown_unit_is_rejected():
    with pytest.raises(ValidationError):
        Sauce(id="mayo", name="Mayonnaise", quantity=25, unit="cup", price_cents=30, max_quantity=3)


def test_option_with_negative_price_is_rejected():
    with pytest.raises(ValidationError):
        Extra(id="bacon", name="Bacon", quantity=30, unit="g", price_cents=-1, max_quantity=2)
