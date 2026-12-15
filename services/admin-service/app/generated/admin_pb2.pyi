import catalog_pb2 as _catalog_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ProductSort(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    PRODUCT_SORT_UNSPECIFIED: _ClassVar[ProductSort]
    MOST_SOLD: _ClassVar[ProductSort]
    NAME: _ClassVar[ProductSort]
    PRICE_DESC: _ClassVar[ProductSort]
    PRICE_ASC: _ClassVar[ProductSort]
    MOST_PROFIT: _ClassVar[ProductSort]
    MOST_REVENUE: _ClassVar[ProductSort]
    BEST_MARGIN: _ClassVar[ProductSort]
PRODUCT_SORT_UNSPECIFIED: ProductSort
MOST_SOLD: ProductSort
NAME: ProductSort
PRICE_DESC: ProductSort
PRICE_ASC: ProductSort
MOST_PROFIT: ProductSort
MOST_REVENUE: ProductSort
BEST_MARGIN: ProductSort

class ProductStats(_message.Message):
    __slots__ = ("product_id", "name", "category", "image_url", "base_price_cents", "sold_quantity", "revenue_cents", "cost_cents", "profit_cents", "margin_percent")
    PRODUCT_ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    CATEGORY_FIELD_NUMBER: _ClassVar[int]
    IMAGE_URL_FIELD_NUMBER: _ClassVar[int]
    BASE_PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    SOLD_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    REVENUE_CENTS_FIELD_NUMBER: _ClassVar[int]
    COST_CENTS_FIELD_NUMBER: _ClassVar[int]
    PROFIT_CENTS_FIELD_NUMBER: _ClassVar[int]
    MARGIN_PERCENT_FIELD_NUMBER: _ClassVar[int]
    product_id: str
    name: str
    category: _catalog_pb2.Category
    image_url: str
    base_price_cents: int
    sold_quantity: int
    revenue_cents: int
    cost_cents: int
    profit_cents: int
    margin_percent: float
    def __init__(self, product_id: _Optional[str] = ..., name: _Optional[str] = ..., category: _Optional[_Union[_catalog_pb2.Category, str]] = ..., image_url: _Optional[str] = ..., base_price_cents: _Optional[int] = ..., sold_quantity: _Optional[int] = ..., revenue_cents: _Optional[int] = ..., cost_cents: _Optional[int] = ..., profit_cents: _Optional[int] = ..., margin_percent: _Optional[float] = ...) -> None: ...

class SalesTotals(_message.Message):
    __slots__ = ("paid_orders", "sold_quantity", "revenue_cents", "cost_cents", "profit_cents", "margin_percent")
    PAID_ORDERS_FIELD_NUMBER: _ClassVar[int]
    SOLD_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    REVENUE_CENTS_FIELD_NUMBER: _ClassVar[int]
    COST_CENTS_FIELD_NUMBER: _ClassVar[int]
    PROFIT_CENTS_FIELD_NUMBER: _ClassVar[int]
    MARGIN_PERCENT_FIELD_NUMBER: _ClassVar[int]
    paid_orders: int
    sold_quantity: int
    revenue_cents: int
    cost_cents: int
    profit_cents: int
    margin_percent: float
    def __init__(self, paid_orders: _Optional[int] = ..., sold_quantity: _Optional[int] = ..., revenue_cents: _Optional[int] = ..., cost_cents: _Optional[int] = ..., profit_cents: _Optional[int] = ..., margin_percent: _Optional[float] = ...) -> None: ...

class ListProductStatsRequest(_message.Message):
    __slots__ = ("category", "sort")
    CATEGORY_FIELD_NUMBER: _ClassVar[int]
    SORT_FIELD_NUMBER: _ClassVar[int]
    category: _catalog_pb2.Category
    sort: ProductSort
    def __init__(self, category: _Optional[_Union[_catalog_pb2.Category, str]] = ..., sort: _Optional[_Union[ProductSort, str]] = ...) -> None: ...

class ListProductStatsResponse(_message.Message):
    __slots__ = ("products", "totals")
    PRODUCTS_FIELD_NUMBER: _ClassVar[int]
    TOTALS_FIELD_NUMBER: _ClassVar[int]
    products: _containers.RepeatedCompositeFieldContainer[ProductStats]
    totals: SalesTotals
    def __init__(self, products: _Optional[_Iterable[_Union[ProductStats, _Mapping]]] = ..., totals: _Optional[_Union[SalesTotals, _Mapping]] = ...) -> None: ...
