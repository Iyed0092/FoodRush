
from typing import Literal
from pydantic import BaseModel, ConfigDict



class Ingredient(BaseModel):
    id: str
    name: str
    quantity: int
    unit: Literal["g", "ml", "piece"]
    removable: bool


class Extra(BaseModel):
    id: str
    name: str
    price_cents: int
    max_quantity: int = 2


class Sauce(BaseModel):
    id: str
    name: str
    max_quantity: int = 5


class Choice(BaseModel):
    id: str
    name: str


class MenuOptions(BaseModel):
    supplement_cents: int
    sides: list[Choice]
    drinks: list[Choice]


class ProductConfiguration(BaseModel):
    product_id: str
    ingredients: list[Ingredient]
    extras: list[Extra]
    sauces: list[Sauce]
    free_sauce_portions: int
    extra_sauce_price_cents: int
    menu: MenuOptions | None = None



class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    category_id: str
    base_price_cents: int


class ProductDetail(ProductResponse):
    configuration: ProductConfiguration
