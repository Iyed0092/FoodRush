"""Tables des commandes.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def option_line_table(name: str, option_column: str) -> None:
    """Lignes "extra" et "sauce" d'un produit commandé : clé primaire (order_item_id, option)."""
    op.create_table(
        name,
        sa.Column("order_item_id", sa.String(36), sa.ForeignKey("order_items.id"), primary_key=True),
        sa.Column(option_column, sa.String(50), primary_key=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price_cents", sa.Integer(), nullable=False),
    )


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("total_price_cents", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "order_items",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("order_id", sa.String(36), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("base_product_id", sa.String(50), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price_cents", sa.Integer(), nullable=False),
        sa.Column("total_price_cents", sa.Integer(), nullable=False),
    )
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])

    op.create_table(
        "order_item_removed_ingredients",
        sa.Column("order_item_id", sa.String(36), sa.ForeignKey("order_items.id"), primary_key=True),
        sa.Column("ingredient_id", sa.String(50), primary_key=True),
    )
    option_line_table("order_item_extras", "extra_id")
    option_line_table("order_item_sauces", "sauce_id")
    op.create_table(
        "order_item_beverages",
        sa.Column("order_item_id", sa.String(36), sa.ForeignKey("order_items.id"), primary_key=True),
        sa.Column("beverage_id", sa.String(50), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price_cents", sa.Integer(), nullable=False),
    )
