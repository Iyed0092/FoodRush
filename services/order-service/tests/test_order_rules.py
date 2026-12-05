"""Règles de validation et de prix (sans base de données ni réseau : catalogue simulé)."""

import pytest
from pydantic import ValidationError

from app.order_service import InvalidOrderError, build_order_item
from app.schemas import ItemRequest, OptionChoice


def build(catalog, **fields):
    request = ItemRequest(**({"base_product_id": "chicken-burger", "quantity": 1} | fields))
    return build_order_item(request, catalog.get_product(request.base_product_id))


def test_price_of_a_fully_customized_burger(catalog):
    item = build(
        catalog,
        quantity=2,
        removed_ingredient_ids=["tomato"],
        extras=[OptionChoice(id="cheddar", quantity=2), OptionChoice(id="bacon", quantity=1)],
        sauces=[OptionChoice(id="mayonnaise", quantity=2), OptionChoice(id="algerian", quantity=1)],
        beverage=OptionChoice(id="cola", quantity=1),
    )
    # 850 + 2×100 + 1×150 + 2×30 + 1×50 + 1×250 = 1560 centimes par burger, × 2 burgers
    assert item.total_price_cents == 3120
    assert item.base_product.unit_price_cents == 850
    assert [(extra.extra_id, extra.unit_price_cents) for extra in item.extras] == [("cheddar", 100), ("bacon", 150)]


def test_removing_ingredients_does_not_reduce_the_price(catalog):
    item = build(catalog, removed_ingredient_ids=["tomato", "lettuce"])
    assert item.removed_ingredient_ids == ["tomato", "lettuce"]
    assert item.total_price_cents == 850


def test_removing_a_non_removable_ingredient_is_rejected(catalog):
    with pytest.raises(InvalidOrderError, match="ne peut pas être retiré"):
        build(catalog, removed_ingredient_ids=["bread"])


def test_removing_an_ingredient_of_another_recipe_is_rejected(catalog):
    with pytest.raises(InvalidOrderError, match="ne fait pas partie"):
        build(catalog, removed_ingredient_ids=["pickles"])


def test_removing_the_same_ingredient_twice_is_rejected(catalog):
    with pytest.raises(InvalidOrderError, match="deux fois"):
        build(catalog, removed_ingredient_ids=["tomato", "tomato"])


def test_option_not_offered_with_the_product_is_rejected(catalog):
    with pytest.raises(InvalidOrderError, match="non disponible"):
        build(catalog, extras=[OptionChoice(id="ham", quantity=1)])
    with pytest.raises(InvalidOrderError, match="non disponible"):
        build(catalog, sauces=[OptionChoice(id="chocolate-sauce", quantity=1)])


def test_sauce_of_the_burger_is_not_available_on_the_brownie(catalog):
    with pytest.raises(InvalidOrderError, match="non disponible"):
        build(catalog, base_product_id="brownie", sauces=[OptionChoice(id="mayonnaise", quantity=1)])


def test_quantity_above_the_catalogue_limit_is_rejected(catalog):
    with pytest.raises(InvalidOrderError, match="maximum"):
        build(catalog, extras=[OptionChoice(id="bacon", quantity=3)])  # 2 portions maximum


def test_same_option_on_two_lines_is_rejected(catalog):
    with pytest.raises(InvalidOrderError, match="deux fois"):
        build(catalog, sauces=[OptionChoice(id="mayonnaise", quantity=1), OptionChoice(id="mayonnaise", quantity=1)])


def test_unknown_product_and_unknown_beverage_are_rejected(catalog):
    with pytest.raises(InvalidOrderError, match="Produit inconnu"):
        build(catalog, base_product_id="sushi")
    with pytest.raises(InvalidOrderError, match="Boisson"):
        build(catalog, beverage=OptionChoice(id="champagne", quantity=1))


@pytest.mark.parametrize("quantity", [0, -1, 21])
def test_invalid_product_quantities_are_rejected(quantity):
    with pytest.raises(ValidationError):
        ItemRequest(base_product_id="chicken-burger", quantity=quantity)


def test_zero_portion_of_sauce_is_rejected():
    with pytest.raises(ValidationError):
        OptionChoice(id="mayonnaise", quantity=0)
