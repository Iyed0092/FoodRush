"""Migration de DONNÉES : ordre des recettes créées avant la colonne "position".

Les 9 produits de la première version existaient avant la migration 0002 :
tous leurs ingrédients ont reçu la position 0, et leur ordre d'affichage était
donc aléatoire. On leur redonne ici l'ordre de la recette (du pain vers la garniture).
Sur une base neuve, ces UPDATE ne trouvent aucune ligne et ne font rien.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

RECIPE_ORDER = {
    "chicken-burger": ["bread", "chicken", "tomato", "lettuce", "mayonnaise"],
    "beef-burger": ["bread", "beef", "cheddar", "onion", "pickles"],
    "veggie-burger": ["bread", "veggie-patty", "tomato", "lettuce", "yogurt-sauce"],
    "margherita": ["dough", "tomato-sauce", "mozzarella", "basil"],
    "pepperoni": ["dough", "tomato-sauce", "mozzarella", "pepperoni"],
    "vegetarian-pizza": ["dough", "tomato-sauce", "mozzarella", "mushrooms", "corn", "olives"],
    "chicken-wrap": ["tortilla", "chicken", "lettuce", "tomato", "garlic-sauce"],
    "falafel-wrap": ["tortilla", "falafel", "hummus", "lettuce", "cucumber"],
    "beef-wrap": ["tortilla", "beef", "peppers", "cheddar", "lettuce"],
}


def upgrade() -> None:
    update = sa.text(
        "UPDATE product_ingredients SET position = :position "
        "WHERE product_id = :product_id AND id = :ingredient_id"
    )
    for product_id, ingredient_ids in RECIPE_ORDER.items():
        for position, ingredient_id in enumerate(ingredient_ids):
            op.execute(update.bindparams(position=position, product_id=product_id, ingredient_id=ingredient_id))
