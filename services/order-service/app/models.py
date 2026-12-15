"""
Tables PostgreSQL de l'Order Service, décrites avec SQLAlchemy.

  orders 1──N order_items 1──N order_item_extras
                          1──N order_item_sauces
                          1──N order_item_removed_ingredients
                          1──0..1 order_item_beverages
  outbox_events : événements à publier sur Redis (voir events.py)

Le produit de base choisi (identifiant, quantité, prix unitaire) est stocké
directement dans order_items : pas besoin d'une table par classe Pydantic.

Les colonnes base_product_id, extra_id, sauce_id, beverage_id et ingredient_id
désignent des objets du CATALOGUE, qui vit dans une autre base : ce sont des
références logiques, sans clé étrangère SQL.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OrderRow(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # UUID
    status: Mapped[str] = mapped_column(String(30))
    total_price_cents: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    items: Mapped[list["OrderItemRow"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="OrderItemRow.position"
    )


class OutboxEventRow(Base):
    """Événement "order.created" enregistré dans la MÊME transaction que la commande,
    puis publié sur Redis. published_at vide = pas encore publié."""

    __tablename__ = "outbox_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # UUID = event_id
    event_type: Mapped[str] = mapped_column(String(50))
    order_id: Mapped[str] = mapped_column(String(36))
    amount_cents: Mapped[int]
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)


class OrderItemRow(Base):
    __tablename__ = "order_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # UUID
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), index=True)
    position: Mapped[int]  # ordre des lignes dans la commande
    # SelectedBaseProduct, "à plat" :
    base_product_id: Mapped[str] = mapped_column(String(50))
    quantity: Mapped[int]
    unit_price_cents: Mapped[int]
    total_price_cents: Mapped[int]

    removed_ingredients: Mapped[list["OrderItemRemovedIngredientRow"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )
    extras: Mapped[list["OrderItemExtraRow"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    sauces: Mapped[list["OrderItemSauceRow"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    # uselist=False : au plus UNE boisson par ligne de commande.
    beverage: Mapped["OrderItemBeverageRow | None"] = relationship(
        cascade="all, delete-orphan", lazy="selectin", uselist=False
    )


# Clés primaires composées (order_item_id, xxx_id) : une même option ne peut
# apparaître qu'une fois par ligne ; sa quantité dit combien de portions.


class OrderItemRemovedIngredientRow(Base):
    __tablename__ = "order_item_removed_ingredients"

    order_item_id: Mapped[str] = mapped_column(ForeignKey("order_items.id"), primary_key=True)
    ingredient_id: Mapped[str] = mapped_column(String(50), primary_key=True)


class OrderItemExtraRow(Base):
    __tablename__ = "order_item_extras"

    order_item_id: Mapped[str] = mapped_column(ForeignKey("order_items.id"), primary_key=True)
    extra_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    quantity: Mapped[int]
    unit_price_cents: Mapped[int]


class OrderItemSauceRow(Base):
    __tablename__ = "order_item_sauces"

    order_item_id: Mapped[str] = mapped_column(ForeignKey("order_items.id"), primary_key=True)
    sauce_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    quantity: Mapped[int]
    unit_price_cents: Mapped[int]


class OrderItemBeverageRow(Base):
    __tablename__ = "order_item_beverages"

    # La clé primaire est order_item_id seul : une ligne de commande a au plus une boisson.
    order_item_id: Mapped[str] = mapped_column(ForeignKey("order_items.id"), primary_key=True)
    beverage_id: Mapped[str] = mapped_column(String(50))
    quantity: Mapped[int]
    unit_price_cents: Mapped[int]
