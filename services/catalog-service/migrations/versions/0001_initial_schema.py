"""Schéma de la première version : produits et recettes.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("category", sa.Enum("BURGER", "PIZZA", "WRAP", name="category"), nullable=False),
        sa.Column("base_price_cents", sa.Integer(), nullable=False),
        sa.Column("image_url", sa.String(255), nullable=False),
        sa.Column("description", sa.String(255), nullable=False),
    )
    op.create_index("ix_products_category", "products", ["category"])

    op.create_table(
        "product_ingredients",
        sa.Column("product_id", sa.String(50), sa.ForeignKey("products.id"), primary_key=True),
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit", sa.String(10), nullable=False),
        sa.Column("removable", sa.Boolean(), nullable=False),
    )
