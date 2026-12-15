"""
Coûts d'achat de démonstration (en centimes), insérés par seed.py.

Hypothèse de gestion, pas un relevé de fournisseurs : en restauration rapide, le
coût des ingrédients ("food cost") représente en général 25 à 35 % du prix de
vente. Nous avons fixé chaque coût dans cet ordre de grandeur, en tenant compte
des ingrédients chers (saumon, bœuf, jus pressé) et bon marché (pâte, sauces,
sodas). Les marges varient donc d'un produit à l'autre, comme dans la réalité.

Un élément absent de ces tables (nouveau produit du Catalogue) est estimé à
DEFAULT_COST_RATIO de son prix de vente : voir admin_service.unit_cost().
"""

from app.schemas import ItemType

DEFAULT_COST_RATIO = 0.35

# Coût d'UN produit de base (sa recette)
PRODUCT_COSTS = {
    "chicken-burger": 255,
    "veggie-burger": 285,
    "beef-burger": 330,
    "bacon-bbq-burger": 415,
    "margherita": 210,
    "vegetarian-pizza": 290,
    "pizza-reine": 310,
    "pepperoni": 340,
    "falafel-wrap": 190,
    "chicken-wrap": 240,
    "beef-wrap": 275,
    "tacos-chicken": 265,
    "tacos-cordon-bleu": 280,
    "tacos-mixte-gratine": 410,
    "banh-mi": 240,
    "club-sandwich": 285,
    "philly-cheesesteak": 420,
    "chicken-tenders": 250,
    "hot-wings": 300,
    "fried-chicken-bucket": 520,
    "greek-salad": 260,
    "caesar-salad": 300,
    "goat-cheese-salad": 330,
    "tofu-buddha-bowl": 300,
    "chicken-burrito-bowl": 370,
    "salmon-poke-bowl": 530,
    "chocolate-brownie": 85,
    "tiramisu": 120,
    "new-york-cheesecake": 140,
}

# Coût d'UNE portion
EXTRA_COSTS = {
    "cheddar": 25,
    "bacon": 45,
    "beef-patty": 120,
    "crispy-chicken": 95,
    "grilled-chicken": 80,
    "ground-beef": 75,
    "cordon-bleu": 70,
    "tender": 45,
    "fried-egg": 18,
    "avocado": 55,
    "jalapenos": 12,
    "crispy-onions": 10,
    "caramelized-onions": 14,
    "goat-cheese": 48,
    "mozzarella": 40,
    "gratin-cheese": 32,
    "feta": 35,
    "parmesan": 28,
    "ham": 35,
    "pepperoni": 42,
    "mushrooms": 18,
    "olives": 15,
    "fries": 45,
    "coleslaw": 30,
    "salmon": 130,
    "tofu": 35,
    "edamame": 20,
    "vanilla-ice-cream": 40,
    "whipped-cream": 10,
    "hazelnuts": 18,
}

SAUCE_COSTS = {
    "ketchup": 5,
    "mayonnaise": 6,
    "bbq": 9,
    "algerian": 9,
    "samurai": 9,
    "white-garlic": 8,
    "honey-mustard": 10,
    "sweet-chili": 9,
    "ranch": 11,
    "chipotle": 12,
    "harissa": 7,
    "cheese-sauce": 22,
    "chili-oil": 8,
    "caesar-dressing": 14,
    "balsamic-vinaigrette": 10,
    "soy-sesame": 9,
    "spicy-mayo": 11,
    "chocolate-sauce": 15,
    "salted-caramel": 16,
    "red-fruit-coulis": 18,
}

BEVERAGE_COSTS = {
    "still-water": 35,
    "sparkling-water": 40,
    "cola": 55,
    "cola-zero": 55,
    "lemon-soda": 55,
    "iced-tea": 60,
    "orange-juice": 120,
    "lemonade": 70,
}

UNIT_COSTS = {
    ItemType.PRODUCT: PRODUCT_COSTS,
    ItemType.EXTRA: EXTRA_COSTS,
    ItemType.SAUCE: SAUCE_COSTS,
    ItemType.BEVERAGE: BEVERAGE_COSTS,
}
