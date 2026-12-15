from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class OrderStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    ORDER_STATUS_UNSPECIFIED: _ClassVar[OrderStatus]
    AWAITING_PAYMENT: _ClassVar[OrderStatus]
    PAID: _ClassVar[OrderStatus]
    PAYMENT_FAILED: _ClassVar[OrderStatus]
ORDER_STATUS_UNSPECIFIED: OrderStatus
AWAITING_PAYMENT: OrderStatus
PAID: OrderStatus
PAYMENT_FAILED: OrderStatus

class OptionChoice(_message.Message):
    __slots__ = ("id", "quantity")
    ID_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    id: str
    quantity: int
    def __init__(self, id: _Optional[str] = ..., quantity: _Optional[int] = ...) -> None: ...

class OrderItemRequest(_message.Message):
    __slots__ = ("base_product_id", "quantity", "removed_ingredient_ids", "extras", "sauces", "beverage")
    BASE_PRODUCT_ID_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    REMOVED_INGREDIENT_IDS_FIELD_NUMBER: _ClassVar[int]
    EXTRAS_FIELD_NUMBER: _ClassVar[int]
    SAUCES_FIELD_NUMBER: _ClassVar[int]
    BEVERAGE_FIELD_NUMBER: _ClassVar[int]
    base_product_id: str
    quantity: int
    removed_ingredient_ids: _containers.RepeatedScalarFieldContainer[str]
    extras: _containers.RepeatedCompositeFieldContainer[OptionChoice]
    sauces: _containers.RepeatedCompositeFieldContainer[OptionChoice]
    beverage: OptionChoice
    def __init__(self, base_product_id: _Optional[str] = ..., quantity: _Optional[int] = ..., removed_ingredient_ids: _Optional[_Iterable[str]] = ..., extras: _Optional[_Iterable[_Union[OptionChoice, _Mapping]]] = ..., sauces: _Optional[_Iterable[_Union[OptionChoice, _Mapping]]] = ..., beverage: _Optional[_Union[OptionChoice, _Mapping]] = ...) -> None: ...

class CreateOrderRequest(_message.Message):
    __slots__ = ("items",)
    ITEMS_FIELD_NUMBER: _ClassVar[int]
    items: _containers.RepeatedCompositeFieldContainer[OrderItemRequest]
    def __init__(self, items: _Optional[_Iterable[_Union[OrderItemRequest, _Mapping]]] = ...) -> None: ...

class SelectedBaseProduct(_message.Message):
    __slots__ = ("base_product_id", "quantity", "unit_price_cents")
    BASE_PRODUCT_ID_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UNIT_PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    base_product_id: str
    quantity: int
    unit_price_cents: int
    def __init__(self, base_product_id: _Optional[str] = ..., quantity: _Optional[int] = ..., unit_price_cents: _Optional[int] = ...) -> None: ...

class SelectedExtra(_message.Message):
    __slots__ = ("extra_id", "quantity", "unit_price_cents")
    EXTRA_ID_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UNIT_PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    extra_id: str
    quantity: int
    unit_price_cents: int
    def __init__(self, extra_id: _Optional[str] = ..., quantity: _Optional[int] = ..., unit_price_cents: _Optional[int] = ...) -> None: ...

class SelectedSauce(_message.Message):
    __slots__ = ("sauce_id", "quantity", "unit_price_cents")
    SAUCE_ID_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UNIT_PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    sauce_id: str
    quantity: int
    unit_price_cents: int
    def __init__(self, sauce_id: _Optional[str] = ..., quantity: _Optional[int] = ..., unit_price_cents: _Optional[int] = ...) -> None: ...

class SelectedBeverage(_message.Message):
    __slots__ = ("beverage_id", "quantity", "unit_price_cents")
    BEVERAGE_ID_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UNIT_PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    beverage_id: str
    quantity: int
    unit_price_cents: int
    def __init__(self, beverage_id: _Optional[str] = ..., quantity: _Optional[int] = ..., unit_price_cents: _Optional[int] = ...) -> None: ...

class OrderItem(_message.Message):
    __slots__ = ("id", "base_product", "removed_ingredient_ids", "extras", "sauces", "beverage", "total_price_cents")
    ID_FIELD_NUMBER: _ClassVar[int]
    BASE_PRODUCT_FIELD_NUMBER: _ClassVar[int]
    REMOVED_INGREDIENT_IDS_FIELD_NUMBER: _ClassVar[int]
    EXTRAS_FIELD_NUMBER: _ClassVar[int]
    SAUCES_FIELD_NUMBER: _ClassVar[int]
    BEVERAGE_FIELD_NUMBER: _ClassVar[int]
    TOTAL_PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    id: str
    base_product: SelectedBaseProduct
    removed_ingredient_ids: _containers.RepeatedScalarFieldContainer[str]
    extras: _containers.RepeatedCompositeFieldContainer[SelectedExtra]
    sauces: _containers.RepeatedCompositeFieldContainer[SelectedSauce]
    beverage: SelectedBeverage
    total_price_cents: int
    def __init__(self, id: _Optional[str] = ..., base_product: _Optional[_Union[SelectedBaseProduct, _Mapping]] = ..., removed_ingredient_ids: _Optional[_Iterable[str]] = ..., extras: _Optional[_Iterable[_Union[SelectedExtra, _Mapping]]] = ..., sauces: _Optional[_Iterable[_Union[SelectedSauce, _Mapping]]] = ..., beverage: _Optional[_Union[SelectedBeverage, _Mapping]] = ..., total_price_cents: _Optional[int] = ...) -> None: ...

class Order(_message.Message):
    __slots__ = ("id", "items", "total_price_cents", "status", "created_at")
    ID_FIELD_NUMBER: _ClassVar[int]
    ITEMS_FIELD_NUMBER: _ClassVar[int]
    TOTAL_PRICE_CENTS_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    id: str
    items: _containers.RepeatedCompositeFieldContainer[OrderItem]
    total_price_cents: int
    status: OrderStatus
    created_at: str
    def __init__(self, id: _Optional[str] = ..., items: _Optional[_Iterable[_Union[OrderItem, _Mapping]]] = ..., total_price_cents: _Optional[int] = ..., status: _Optional[_Union[OrderStatus, str]] = ..., created_at: _Optional[str] = ...) -> None: ...

class CreateOrderResponse(_message.Message):
    __slots__ = ("order",)
    ORDER_FIELD_NUMBER: _ClassVar[int]
    order: Order
    def __init__(self, order: _Optional[_Union[Order, _Mapping]] = ...) -> None: ...

class GetOrderRequest(_message.Message):
    __slots__ = ("order_id",)
    ORDER_ID_FIELD_NUMBER: _ClassVar[int]
    order_id: str
    def __init__(self, order_id: _Optional[str] = ...) -> None: ...

class GetOrderResponse(_message.Message):
    __slots__ = ("order",)
    ORDER_FIELD_NUMBER: _ClassVar[int]
    order: Order
    def __init__(self, order: _Optional[_Union[Order, _Mapping]] = ...) -> None: ...
