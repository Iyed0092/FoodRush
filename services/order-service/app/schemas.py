"""
Schémas Pydantic de l'Order Service.

Deux familles de classes :
  - ce que le CLIENT DEMANDE (OptionChoice, ItemRequest) : des identifiants et
    des quantités, sans aucun prix ;
  - ce que la COMMANDE ENREGISTRE (Selected..., OrderItem, Order) : les mêmes
    choix, complétés par les prix unitaires lus dans le Catalogue au moment
    de la commande (snapshot).

Les identifiants (base_product_id, extra_id...) désignent des objets du
Catalogue : ce sont des références logiques, pas des clés étrangères SQL.
"""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MAX_ITEM_QUANTITY = 20  # nombre maximal de produits identiques dans une même ligne


class OrderStatus(str, Enum):
    AWAITING_PAYMENT = "AWAITING_PAYMENT"  # validée et enregistrée, le client doit la payer
    PAID = "PAID"
    PAYMENT_FAILED = "PAYMENT_FAILED"  # le client peut réessayer


# --- Ce que le client demande ------------------------------------------------


class OptionChoice(BaseModel):
    id: str
    quantity: int = Field(gt=0)  # nombre de portions PAR produit personnalisé


class ItemRequest(BaseModel):
    base_product_id: str
    quantity: int = Field(gt=0, le=MAX_ITEM_QUANTITY)
    removed_ingredient_ids: list[str] = Field(default_factory=list)
    extras: list[OptionChoice] = Field(default_factory=list)
    sauces: list[OptionChoice] = Field(default_factory=list)
    beverage: OptionChoice | None = None


# --- Ce que le Payment Service annonce (événements Redis) ------------------------


class PaymentEvent(BaseModel):
    event_id: str
    event_type: Literal["order.paid", "payment.failed"]
    order_id: str


# --- Ce que la commande enregistre ---------------------------------------------
# from_attributes=True : ces classes peuvent se construire depuis les lignes SQLAlchemy.


class SelectedBaseProduct(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    base_product_id: str
    quantity: int = Field(gt=0)  # nombre de produits identiquement personnalisés
    unit_price_cents: int = Field(ge=0)


class SelectedExtra(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    extra_id: str
    quantity: int = Field(gt=0)
    unit_price_cents: int = Field(ge=0)


class SelectedSauce(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sauce_id: str
    quantity: int = Field(gt=0)
    unit_price_cents: int = Field(ge=0)


class SelectedBeverage(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    beverage_id: str
    quantity: int = Field(gt=0)
    unit_price_cents: int = Field(ge=0)


class OrderItem(BaseModel):
    """Une configuration précise d'un produit. Pas d'attribut quantity ici :
    le nombre de produits identiques est base_product.quantity."""

    id: str
    base_product: SelectedBaseProduct
    removed_ingredient_ids: list[str] = Field(default_factory=list)
    extras: list[SelectedExtra] = Field(default_factory=list)
    sauces: list[SelectedSauce] = Field(default_factory=list)
    beverage: SelectedBeverage | None = None
    total_price_cents: int


class Order(BaseModel):
    id: str
    items: list[OrderItem]
    total_price_cents: int
    status: OrderStatus
    created_at: datetime
