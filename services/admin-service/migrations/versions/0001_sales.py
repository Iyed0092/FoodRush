"""Coûts unitaires et ventes.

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
        "unit_costs",
        sa.Column("item_type", sa.String(20), primary_key=True),
        sa.Column("item_id", sa.String(50), primary_key=True),
        sa.Column("cost_cents", sa.Integer(), nullable=False),
    )
    op.create_table(
        "sold_orders",
        sa.Column("order_id", sa.String(36), primary_key=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "sale_lines",
        sa.Column("order_id", sa.String(36), sa.ForeignKey("sold_orders.order_id"), primary_key=True),
        sa.Column("position", sa.Integer(), primary_key=True),
        sa.Column("product_id", sa.String(50), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("revenue_cents", sa.Integer(), nullable=False),
        sa.Column("cost_cents", sa.Integer(), nullable=False),
    )
    op.create_index("ix_sale_lines_product_id", "sale_lines", ["product_id"])
