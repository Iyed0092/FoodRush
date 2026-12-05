"""
Schémas Pydantic : la forme des données "métier" manipulées par le service.

Pydantic VALIDE les données (types, valeurs autorisées) mais ne sait rien
de PostgreSQL. Les tables de la base sont décrites séparément dans models.py.
"""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# Unités de mesure utilisées pour les ingrédients et les portions d'options.
Unit = Literal["g", "ml", "piece"]


class Category(str, Enum):
    """Catégories de produits. Hériter de `str` permet d'utiliser
    directement Category.BURGER comme une chaîne ("BURGER")."""

    BURGER = "BURGER"
    PIZZA = "PIZZA"
    WRAP = "WRAP"
    FRENCH_TACOS = "FRENCH_TACOS"
    SANDWICH = "SANDWICH"
    FRIED_CHICKEN = "FRIED_CHICKEN"
    SALAD = "SALAD"
    BOWL = "BOWL"
    DESSERT = "DESSERT"


class Ingredient(BaseModel):
    """Un ingrédient de la RECETTE d'un produit (ex. 30 g de tomate dans le Chicken Burger)."""

    # from_attributes=True : Pydantic peut se construire à partir d'un objet
    # SQLAlchemy (il lit ses attributs : row.id, row.name, ...).
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    quantity: int = Field(gt=0)
    unit: Unit
    removable: bool  # le client peut-il le retirer ? (sans baisse de prix)


class BasicProduct(BaseModel):
    """Un produit de base, tel qu'il sort de la cuisine sans personnalisation."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    category: Category
    base_price_cents: int = Field(gt=0)  # en centimes : 850 = 8,50 €
    image_url: str
    description: str = ""
    ingredients: list[Ingredient] = []


# ---------------------------------------------------------------------------
# Options de personnalisation : sauces, extras et boissons.
#
# Elles sont toutes vendues "à la portion" et ont donc les mêmes attributs :
#   - quantity + unit : contenu d'UNE portion standard (ex. 30 g de cheddar) ;
#   - price_cents     : prix d'UNE portion (ex. 100 = 1,00 €) ;
#   - max_quantity    : nombre maximal de portions par produit personnalisé.
#
# Le NOMBRE de portions choisi par un client n'est pas ici : c'est une
# information de la commande, stockée par l'Order Service.
# ---------------------------------------------------------------------------


class CustomizationOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    quantity: int = Field(gt=0)
    unit: Unit
    price_cents: int = Field(ge=0)
    max_quantity: int = Field(gt=0)


class Sauce(CustomizationOption):
    """Ex. : Sauce algérienne, 25 ml, 0,50 €, 3 portions maximum."""


class Extra(CustomizationOption):
    """Ex. : Cheddar, 30 g, 1,00 €, 3 portions maximum."""


class Beverage(CustomizationOption):
    """Ex. : Cola, 330 ml, 2,50 €, 4 boissons maximum."""


class ProductDetails(BaseModel):
    """Un produit de base + tout ce que le client peut lui ajouter.
    Les sauces et extras sont propres au produit ; les boissons sont communes à tous."""

    product: BasicProduct
    sauces: list[Sauce]
    extras: list[Extra]
    beverages: list[Beverage]
