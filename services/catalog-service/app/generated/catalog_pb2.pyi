from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Category(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    CATEGORY_UNSPECIFIED: _ClassVar[Category]
    BURGER: _ClassVar[Category]
    PIZZA: _ClassVar[Category]
    WRAP: _ClassVar[Category]
    FRENCH_TACOS: _ClassVar[Category]
    SANDWICH: _ClassVar[Category]
    FRIED_CHICKEN: _ClassVar[Category]
    SALAD: _ClassVar[Category]
    BOWL: _ClassVar[Category]
    DESSERT: _ClassVar[Category]
CATEGORY_UNSPECIFIED: Category
BURGER: Category
PIZZA: Category
WRAP: Category
FRENCH_TACOS: Category
SANDWICH: Category
FRIED_CHICKEN: Category
SALAD: Category
BOWL: Category
DESSERT: Category

class Ingredient(_message.Message):
    __slots__ = ("id", "name", "quantity", "unit", "removable")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UNIT_FIELD_NUMBER: _ClassVar[int]
    REMOVABLE_FIELD_NUMBER: _ClassVar[int]
    id: str
    name: str
    quantity: int
    unit: str
    removable: bool
    def __init__(self, id: _Optional[str] = ..., name: _Optional[str] = ..., quantity: _Optional[int] = ..., unit: _Optional[str] = ..., removable: _Optional[bool] = ...) -> None: ...

class Product(_message.Message):
    __slots__ = ("id", "name", "category", "base_price_cents", "image_url", "description", "ingredients")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    CATEGORY_FIELD_NUMBER: _ClassVar[int]
    BASE_PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    IMAGE_URL_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    INGREDIENTS_FIELD_NUMBER: _ClassVar[int]
    id: str
    name: str
    category: Category
    base_price_cents: int
    image_url: str
    description: str
    ingredients: _containers.RepeatedCompositeFieldContainer[Ingredient]
    def __init__(self, id: _Optional[str] = ..., name: _Optional[str] = ..., category: _Optional[_Union[Category, str]] = ..., base_price_cents: _Optional[int] = ..., image_url: _Optional[str] = ..., description: _Optional[str] = ..., ingredients: _Optional[_Iterable[_Union[Ingredient, _Mapping]]] = ...) -> None: ...

class Sauce(_message.Message):
    __slots__ = ("id", "name", "quantity", "unit", "price_cents", "max_quantity")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UNIT_FIELD_NUMBER: _ClassVar[int]
    PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    MAX_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    id: str
    name: str
    quantity: int
    unit: str
    price_cents: int
    max_quantity: int
    def __init__(self, id: _Optional[str] = ..., name: _Optional[str] = ..., quantity: _Optional[int] = ..., unit: _Optional[str] = ..., price_cents: _Optional[int] = ..., max_quantity: _Optional[int] = ...) -> None: ...

class Extra(_message.Message):
    __slots__ = ("id", "name", "quantity", "unit", "price_cents", "max_quantity")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UNIT_FIELD_NUMBER: _ClassVar[int]
    PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    MAX_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    id: str
    name: str
    quantity: int
    unit: str
    price_cents: int
    max_quantity: int
    def __init__(self, id: _Optional[str] = ..., name: _Optional[str] = ..., quantity: _Optional[int] = ..., unit: _Optional[str] = ..., price_cents: _Optional[int] = ..., max_quantity: _Optional[int] = ...) -> None: ...

class Beverage(_message.Message):
    __slots__ = ("id", "name", "quantity", "unit", "price_cents", "max_quantity")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UNIT_FIELD_NUMBER: _ClassVar[int]
    PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    MAX_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    id: str
    name: str
    quantity: int
    unit: str
    price_cents: int
    max_quantity: int
    def __init__(self, id: _Optional[str] = ..., name: _Optional[str] = ..., quantity: _Optional[int] = ..., unit: _Optional[str] = ..., price_cents: _Optional[int] = ..., max_quantity: _Optional[int] = ...) -> None: ...

class ListCategoriesRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ListCategoriesResponse(_message.Message):
    __slots__ = ("categories",)
    CATEGORIES_FIELD_NUMBER: _ClassVar[int]
    categories: _containers.RepeatedScalarFieldContainer[Category]
    def __init__(self, categories: _Optional[_Iterable[_Union[Category, str]]] = ...) -> None: ...

class ListProductsByCategoryRequest(_message.Message):
    __slots__ = ("category",)
    CATEGORY_FIELD_NUMBER: _ClassVar[int]
    category: Category
    def __init__(self, category: _Optional[_Union[Category, str]] = ...) -> None: ...

class ListProductsByCategoryResponse(_message.Message):
    __slots__ = ("products",)
    PRODUCTS_FIELD_NUMBER: _ClassVar[int]
    products: _containers.RepeatedCompositeFieldContainer[Product]
    def __init__(self, products: _Optional[_Iterable[_Union[Product, _Mapping]]] = ...) -> None: ...

class GetProductRequest(_message.Message):
    __slots__ = ("product_id",)
    PRODUCT_ID_FIELD_NUMBER: _ClassVar[int]
    product_id: str
    def __init__(self, product_id: _Optional[str] = ...) -> None: ...

class GetProductResponse(_message.Message):
    __slots__ = ("product", "sauces", "extras", "beverages")
    PRODUCT_FIELD_NUMBER: _ClassVar[int]
    SAUCES_FIELD_NUMBER: _ClassVar[int]
    EXTRAS_FIELD_NUMBER: _ClassVar[int]
    BEVERAGES_FIELD_NUMBER: _ClassVar[int]
    product: Product
    sauces: _containers.RepeatedCompositeFieldContainer[Sauce]
    extras: _containers.RepeatedCompositeFieldContainer[Extra]
    beverages: _containers.RepeatedCompositeFieldContainer[Beverage]
    def __init__(self, product: _Optional[_Union[Product, _Mapping]] = ..., sauces: _Optional[_Iterable[_Union[Sauce, _Mapping]]] = ..., extras: _Optional[_Iterable[_Union[Extra, _Mapping]]] = ..., beverages: _Optional[_Iterable[_Union[Beverage, _Mapping]]] = ...) -> None: ...
