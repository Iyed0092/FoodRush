"""Options de personnalisation et nouvelles catégories.

- 6 nouvelles valeurs dans l'enum PostgreSQL "category" ;
- colonne "position" pour afficher les ingrédients dans l'ordre de la recette ;
- tables sauces, extras, beverages ;
- tables d'association product_sauces et product_extras (Many-to-Many).

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

NEW_CATEGORIES = ["FRENCH_TACOS", "SANDWICH", "FRIED_CHICKEN", "SALAD", "BOWL", "DESSERT"]


def option_table(name: str) -> None:
    """Les trois tables d'options ont les mêmes colonnes (voir OptionColumns dans models.py)."""
    op.create_table(
        name,
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit", sa.String(10), nullable=False),
        sa.Column("price_cents", sa.Integer(), nullable=False),
        sa.Column("max_quantity", sa.Integer(), nullable=False),
    )


def upgrade() -> None:
    # Ajouter une valeur à un enum PostgreSQL ne modifie aucune ligne existante.
    for category in NEW_CATEGORIES:
        op.execute(f"ALTER TYPE category ADD VALUE IF NOT EXISTS '{category}'")

    # server_default="0" : les ingrédients déjà présents reçoivent la position 0.
    op.add_column(
        "product_ingredients",
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
    )

    option_table("sauces")
    option_table("extras")
    option_table("beverages")

    op.create_table(
        "product_sauces",
        sa.Column("product_id", sa.String(50), sa.ForeignKey("products.id"), primary_key=True),
        sa.Column("sauce_id", sa.String(50), sa.ForeignKey("sauces.id"), primary_key=True),
    )
    op.create_table(
        "product_extras",
        sa.Column("product_id", sa.String(50), sa.ForeignKey("products.id"), primary_key=True),
        sa.Column("extra_id", sa.String(50), sa.ForeignKey("extras.id"), primary_key=True),
    )
