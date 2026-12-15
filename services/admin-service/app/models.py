"""
Tables PostgreSQL de l'Admin Service, décrites avec SQLAlchemy.

  unit_costs     : coût d'achat (ingrédients) d'un produit, d'un extra, d'une sauce
                   ou d'une boisson. Donnée de gestion PROPRE à l'administration :
                   le Catalogue, public, ne la connaît pas.
  sold_orders 1──N sale_lines : les commandes payées et leurs produits vendus.

order_id, product_id et item_id désignent des objets de l'Order Service et du
Catalogue, qui vivent dans d'autres bases : ce sont des références logiques,
sans clé étrangère SQL.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UnitCostRow(Base):
    __tablename__ = "unit_costs"

    item_type: Mapped[str] = mapped_column(String(20), primary_key=True)  # voir schemas.ItemType
    item_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    cost_cents: Mapped[int]  # coût d'UNE unité ou d'UNE portion


class SoldOrderRow(Base):
    """Une commande payée, enregistrée une seule fois (clé primaire = identifiant de commande)."""

    __tablename__ = "sold_orders"

    order_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # date de l'événement order.paid
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    lines: Mapped[list["SaleLineRow"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="SaleLineRow.position"
    )


class SaleLineRow(Base):
    """Un produit personnalisé vendu, avec son chiffre d'affaires et ses dépenses figés."""

    __tablename__ = "sale_lines"

    order_id: Mapped[str] = mapped_column(ForeignKey("sold_orders.order_id"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)  # rang de la ligne dans la commande
    product_id: Mapped[str] = mapped_column(String(50), index=True)
    quantity: Mapped[int]
    revenue_cents: Mapped[int]
    cost_cents: Mapped[int]
