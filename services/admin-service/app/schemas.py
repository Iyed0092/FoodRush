"""
Schémas Pydantic de l'Admin Service.

  - PaymentEvent : un événement lu sur le stream "payments.events" ;
  - SaleLine     : un produit personnalisé VENDU (une ligne d'une commande payée),
                   avec son chiffre d'affaires et ses dépenses figés au moment de la vente ;
  - ProductStats / SalesTotals : ce que la page d'administration affiche.

Les identifiants (order_id, product_id) désignent des objets d'autres services :
ce sont des références logiques, pas des clés étrangères SQL.
"""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class ItemType(str, Enum):
    """Ce qu'un coût unitaire décrit (table unit_costs)."""

    PRODUCT = "product"
    EXTRA = "extra"
    SAUCE = "sauce"
    BEVERAGE = "beverage"


class ProductSort(str, Enum):
    """Mêmes noms que l'énumération ProductSort de admin.proto."""

    MOST_SOLD = "MOST_SOLD"
    NAME = "NAME"
    PRICE_DESC = "PRICE_DESC"
    PRICE_ASC = "PRICE_ASC"
    MOST_PROFIT = "MOST_PROFIT"
    MOST_REVENUE = "MOST_REVENUE"
    BEST_MARGIN = "BEST_MARGIN"


class PaymentEvent(BaseModel):
    """Résultat d'un paiement, publié par le Payment Service. Seul "order.paid" crée des ventes."""

    event_id: str
    event_type: Literal["order.paid", "payment.failed"]
    order_id: str
    occurred_at: datetime


class SaleLine(BaseModel):
    """Un produit personnalisé vendu. revenue_cents = ce que le client a payé pour cette
    ligne (extras, sauces et boisson compris) ; cost_cents = ce qu'elle a coûté au restaurant."""

    product_id: str
    quantity: int = Field(gt=0)
    revenue_cents: int = Field(ge=0)
    cost_cents: int = Field(ge=0)


class ProductSales(BaseModel):
    """Ventes cumulées d'un produit, lues dans la base de l'Admin Service."""

    sold_quantity: int = 0
    revenue_cents: int = 0
    cost_cents: int = 0


def margin_percent(profit_cents: int, revenue_cents: int) -> float:
    """Bénéfice / chiffre d'affaires × 100, arrondi à 0,1 ; 0 si rien n'a été vendu."""
    return round(profit_cents * 100 / revenue_cents, 1) if revenue_cents else 0.0


class ProductStats(BaseModel):
    product_id: str
    name: str
    category: str  # nom de la catégorie du Catalogue ("BURGER"...)
    image_url: str
    base_price_cents: int
    sold_quantity: int
    revenue_cents: int
    cost_cents: int

    @property
    def profit_cents(self) -> int:
        return self.revenue_cents - self.cost_cents

    @property
    def margin_percent(self) -> float:
        return margin_percent(self.profit_cents, self.revenue_cents)


class SalesTotals(BaseModel):
    paid_orders: int
    sold_quantity: int
    revenue_cents: int
    cost_cents: int

    @property
    def profit_cents(self) -> int:
        return self.revenue_cents - self.cost_cents

    @property
    def margin_percent(self) -> float:
        return margin_percent(self.profit_cents, self.revenue_cents)
