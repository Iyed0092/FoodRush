"""
Tables PostgreSQL décrites avec SQLAlchemy (ORM).

Une instance de ProductRow = une LIGNE de la table "products".
Ces classes servent uniquement au stockage ; la logique métier est dans
catalog_service.py et la validation des données dans schemas.py.

Toute modification de ce fichier doit être accompagnée d'une migration
Alembic (dossier migrations/versions) : c'est elle qui modifie les bases existantes.
"""

from sqlalchemy import Column, Enum, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.schemas import Category

# --- Tables d'association (Many-to-Many) -------------------------------------
# Une ligne ("chicken-burger", "algerian") signifie : la sauce algérienne est
# proposée avec le Chicken Burger. Un produit propose plusieurs sauces et une
# sauce est proposée avec plusieurs produits.

product_sauces = Table(
    "product_sauces",
    Base.metadata,
    Column("product_id", ForeignKey("products.id"), primary_key=True),
    Column("sauce_id", ForeignKey("sauces.id"), primary_key=True),
)

product_extras = Table(
    "product_extras",
    Base.metadata,
    Column("product_id", ForeignKey("products.id"), primary_key=True),
    Column("extra_id", ForeignKey("extras.id"), primary_key=True),
)


class ProductRow(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    # La catégorie est un enum stocké directement dans la table (pas de table Category).
    category: Mapped[Category] = mapped_column(Enum(Category, name="category"), index=True)
    base_price_cents: Mapped[int]
    image_url: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(String(255), default="")

    # Relation 1-N : un produit possède plusieurs lignes d'ingrédients (sa recette).
    # cascade="all, delete-orphan" : les ingrédients suivent le produit (ajout, suppression).
    # lazy="selectin" : les ingrédients sont chargés en une seule requête supplémentaire.
    ingredients: Mapped[list["IngredientRow"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="IngredientRow.position",
    )

    # Relations N-N via les tables d'association : options proposées avec ce produit.
    sauces: Mapped[list["SauceRow"]] = relationship(
        secondary=product_sauces, lazy="selectin", order_by="SauceRow.name"
    )
    extras: Mapped[list["ExtraRow"]] = relationship(
        secondary=product_extras, lazy="selectin", order_by="ExtraRow.name"
    )


class IngredientRow(Base):
    """Un ingrédient DANS un produit donné (la quantité dépend du produit).
    La clé primaire est le couple (product_id, id) : "tomato" peut exister
    dans plusieurs produits, mais une seule fois par produit."""

    __tablename__ = "product_ingredients"

    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    quantity: Mapped[int]
    unit: Mapped[str] = mapped_column(String(10))  # "g", "ml" ou "piece"
    removable: Mapped[bool]
    position: Mapped[int] = mapped_column(default=0)  # ordre d'affichage dans la recette

    product: Mapped[ProductRow] = relationship(back_populates="ingredients")


class OptionColumns:
    """Colonnes communes aux trois tables d'options (voir CustomizationOption dans schemas.py).
    Cette classe n'est pas une table : SQLAlchemy recopie ses colonnes dans chaque sous-classe."""

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    quantity: Mapped[int]  # contenu d'une portion standard...
    unit: Mapped[str] = mapped_column(String(10))  # ... dans cette unité
    price_cents: Mapped[int]  # prix d'une portion
    max_quantity: Mapped[int]  # portions maximum par produit personnalisé


class SauceRow(OptionColumns, Base):
    __tablename__ = "sauces"


class ExtraRow(OptionColumns, Base):
    __tablename__ = "extras"


class BeverageRow(OptionColumns, Base):
    """Les boissons accompagnent n'importe quel produit : pas de table d'association."""

    __tablename__ = "beverages"
