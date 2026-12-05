"""
Données de démonstration du catalogue FoodRush (insérées par seed.py).

Les quantités des recettes s'appuient sur des ordres de grandeur réels
(voir docs/rapport.md, section « Recherche ») : par exemple ~80 g de sauce
tomate et ~100 g de mozzarella pour une pizza de 30 cm, 40 à 50 g par tender,
150 à 180 g de riz cuit dans un bowl.

Les données sont écrites avec les classes Pydantic : une erreur de saisie
(prix négatif, unité inconnue...) est donc détectée dès le démarrage.
"""

from typing import NamedTuple

from app.schemas import Beverage, BasicProduct, Category, Extra, Ingredient, Sauce


def ingredient(id: str, name: str, quantity: int, unit: str, removable: bool = True) -> Ingredient:
    return Ingredient(id=id, name=name, quantity=quantity, unit=unit, removable=removable)


# --- Options de personnalisation ---------------------------------------------
# (id, nom, contenu d'une portion, unité, prix d'une portion en centimes, portions max)

SAUCES = [
    Sauce(id=id, name=name, quantity=q, unit=unit, price_cents=price, max_quantity=max_q)
    for id, name, q, unit, price, max_q in [
        ("ketchup", "Ketchup", 25, "ml", 30, 3),
        ("mayonnaise", "Mayonnaise", 25, "ml", 30, 3),
        ("bbq", "Sauce barbecue", 25, "ml", 50, 3),
        ("algerian", "Sauce algérienne", 25, "ml", 50, 3),
        ("samurai", "Sauce samouraï", 25, "ml", 50, 3),
        ("white-garlic", "Sauce blanche à l'ail", 25, "ml", 50, 3),
        ("honey-mustard", "Sauce miel-moutarde", 25, "ml", 50, 3),
        ("sweet-chili", "Sauce chili douce", 25, "ml", 50, 3),
        ("ranch", "Sauce ranch", 25, "ml", 60, 3),
        ("chipotle", "Sauce chipotle fumée", 25, "ml", 60, 2),
        ("harissa", "Harissa", 10, "g", 40, 2),
        ("cheese-sauce", "Sauce fromagère", 40, "ml", 80, 2),
        ("chili-oil", "Huile pimentée", 10, "ml", 40, 2),
        ("caesar-dressing", "Sauce César", 30, "ml", 60, 2),
        ("balsamic-vinaigrette", "Vinaigrette balsamique", 30, "ml", 50, 2),
        ("soy-sesame", "Sauce soja-sésame", 25, "ml", 50, 2),
        ("spicy-mayo", "Mayo épicée sriracha", 25, "ml", 60, 2),
        ("chocolate-sauce", "Sauce chocolat", 30, "ml", 60, 2),
        ("salted-caramel", "Caramel au beurre salé", 30, "ml", 60, 2),
        ("red-fruit-coulis", "Coulis de fruits rouges", 30, "ml", 60, 2),
    ]
]

EXTRAS = [
    Extra(id=id, name=name, quantity=q, unit=unit, price_cents=price, max_quantity=max_q)
    for id, name, q, unit, price, max_q in [
        ("cheddar", "Cheddar", 30, "g", 100, 3),
        ("bacon", "Bacon grillé", 30, "g", 150, 2),
        ("beef-patty", "Steak de bœuf", 150, "g", 350, 2),
        ("crispy-chicken", "Filet de poulet croustillant", 120, "g", 300, 2),
        ("grilled-chicken", "Poulet grillé", 100, "g", 250, 2),
        ("ground-beef", "Viande hachée", 100, "g", 250, 2),
        ("cordon-bleu", "Cordon bleu", 1, "piece", 250, 2),
        ("tender", "Tender supplémentaire", 1, "piece", 150, 3),
        ("fried-egg", "Œuf au plat", 1, "piece", 100, 2),
        ("avocado", "Avocat", 50, "g", 150, 2),
        ("jalapenos", "Jalapeños", 15, "g", 60, 2),
        ("crispy-onions", "Oignons frits", 15, "g", 50, 2),
        ("caramelized-onions", "Oignons caramélisés", 30, "g", 70, 2),
        ("goat-cheese", "Chèvre", 40, "g", 150, 2),
        ("mozzarella", "Mozzarella", 50, "g", 150, 2),
        ("gratin-cheese", "Emmental gratiné", 40, "g", 120, 2),
        ("feta", "Feta", 40, "g", 120, 2),
        ("parmesan", "Parmesan", 15, "g", 80, 2),
        ("ham", "Jambon", 40, "g", 120, 2),
        ("pepperoni", "Pepperoni", 30, "g", 150, 2),
        ("mushrooms", "Champignons", 40, "g", 80, 2),
        ("olives", "Olives noires", 20, "g", 60, 2),
        ("fries", "Frites", 120, "g", 250, 2),
        ("coleslaw", "Coleslaw", 80, "g", 150, 2),
        ("salmon", "Saumon cru", 60, "g", 300, 2),
        ("tofu", "Tofu grillé", 80, "g", 150, 2),
        ("edamame", "Edamame", 40, "g", 80, 2),
        ("vanilla-ice-cream", "Boule de glace vanille", 60, "g", 180, 2),
        ("whipped-cream", "Chantilly", 20, "g", 60, 2),
        ("hazelnuts", "Éclats de noisettes", 10, "g", 60, 2),
    ]
]

BEVERAGES = [
    Beverage(id=id, name=name, quantity=q, unit=unit, price_cents=price, max_quantity=4)
    for id, name, q, unit, price in [
        ("still-water", "Eau minérale", 500, "ml", 200),
        ("sparkling-water", "Eau gazeuse", 500, "ml", 220),
        ("cola", "Cola", 330, "ml", 250),
        ("cola-zero", "Cola zéro sucre", 330, "ml", 250),
        ("lemon-soda", "Soda citron", 330, "ml", 250),
        ("iced-tea", "Thé glacé pêche", 330, "ml", 260),
        ("orange-juice", "Jus d'orange pressé", 250, "ml", 350),
        ("lemonade", "Citronnade maison", 400, "ml", 350),
    ]
]


# --- Produits ----------------------------------------------------------------
# Chaque produit est accompagné des identifiants des sauces et extras proposés
# avec lui (tables d'association product_sauces et product_extras).


class DemoProduct(NamedTuple):
    product: BasicProduct
    sauce_ids: list[str]
    extra_ids: list[str]


# Groupes d'options réutilisés par plusieurs produits d'une même famille.
BURGER_SAUCES = ["ketchup", "mayonnaise", "bbq", "algerian", "samurai", "honey-mustard"]
PIZZA_SAUCES = ["chili-oil", "white-garlic", "bbq"]
WRAP_SAUCES = ["white-garlic", "algerian", "samurai", "harissa", "sweet-chili", "mayonnaise"]
TACOS_SAUCES = ["algerian", "samurai", "white-garlic", "bbq", "harissa", "mayonnaise", "ketchup", "cheese-sauce"]
SANDWICH_SAUCES = ["mayonnaise", "ketchup", "bbq", "honey-mustard", "white-garlic"]
FRIED_CHICKEN_SAUCES = ["ketchup", "mayonnaise", "bbq", "honey-mustard", "ranch", "sweet-chili", "samurai"]
SALAD_SAUCES = ["caesar-dressing", "balsamic-vinaigrette", "honey-mustard"]
DESSERT_SAUCES = ["chocolate-sauce", "salted-caramel", "red-fruit-coulis"]
TACOS_EXTRAS = ["cordon-bleu", "grilled-chicken", "ground-beef", "cheddar", "gratin-cheese", "bacon", "fries", "jalapenos"]
SALAD_EXTRAS = ["grilled-chicken", "bacon", "avocado", "feta", "goat-cheese", "parmesan", "fried-egg"]
DESSERT_EXTRAS = ["vanilla-ice-cream", "whipped-cream", "hazelnuts"]


def product(id, name, category, price_cents, description, ingredients, sauce_ids, extra_ids) -> DemoProduct:
    return DemoProduct(
        product=BasicProduct(
            id=id,
            name=name,
            category=category,
            base_price_cents=price_cents,
            image_url=f"/images/products/{id}.jpg",
            description=description,
            ingredients=ingredients,
        ),
        sauce_ids=sauce_ids,
        extra_ids=extra_ids,
    )


DEMO_PRODUCTS = [
    # --- Burgers -----------------------------------------------------------
    product(
        "chicken-burger", "Chicken Burger", Category.BURGER, 850,
        "Poulet croustillant, tomate, salade fraîche et mayonnaise.",
        [
            ingredient("bread", "Pain burger", 1, "piece", removable=False),
            ingredient("chicken", "Poulet", 130, "g", removable=False),
            ingredient("tomato", "Tomate", 30, "g"),
            ingredient("lettuce", "Salade", 25, "g"),
            ingredient("mayonnaise", "Mayonnaise", 15, "g"),
        ],
        BURGER_SAUCES,
        ["cheddar", "bacon", "crispy-chicken", "fried-egg", "avocado", "jalapenos", "crispy-onions", "fries"],
    ),
    product(
        "beef-burger", "Beef Burger", Category.BURGER, 950,
        "Steak de bœuf grillé, cheddar fondant, oignons et cornichons.",
        [
            ingredient("bread", "Pain burger", 1, "piece", removable=False),
            ingredient("beef", "Steak de bœuf", 150, "g", removable=False),
            ingredient("cheddar", "Cheddar", 20, "g"),
            ingredient("onion", "Oignons", 15, "g"),
            ingredient("pickles", "Cornichons", 10, "g"),
        ],
        BURGER_SAUCES,
        ["cheddar", "bacon", "beef-patty", "fried-egg", "caramelized-onions", "jalapenos", "crispy-onions", "fries"],
    ),
    product(
        "veggie-burger", "Veggie Burger", Category.BURGER, 890,
        "Galette de légumes et pois chiches, tomate, salade et sauce yaourt.",
        [
            ingredient("bread", "Pain burger", 1, "piece", removable=False),
            ingredient("veggie-patty", "Galette de légumes", 120, "g", removable=False),
            ingredient("tomato", "Tomate", 30, "g"),
            ingredient("lettuce", "Salade", 25, "g"),
            ingredient("yogurt-sauce", "Sauce yaourt", 15, "g"),
        ],
        BURGER_SAUCES,
        ["cheddar", "goat-cheese", "avocado", "fried-egg", "caramelized-onions", "fries"],
    ),
    product(
        "bacon-bbq-burger", "Bacon BBQ Burger", Category.BURGER, 1150,
        "Steak de bœuf 150 g, cheddar affiné, bacon grillé, oignons frits et sauce barbecue fumée.",
        [
            ingredient("bread", "Pain brioché", 1, "piece", removable=False),
            ingredient("beef", "Steak de bœuf", 150, "g", removable=False),
            ingredient("cheddar", "Cheddar affiné", 30, "g"),
            ingredient("bacon", "Bacon grillé", 30, "g"),
            ingredient("crispy-onions", "Oignons frits", 15, "g"),
            ingredient("lettuce", "Salade", 20, "g"),
            ingredient("bbq-sauce", "Sauce barbecue", 20, "g"),
        ],
        BURGER_SAUCES,
        ["cheddar", "bacon", "beef-patty", "fried-egg", "caramelized-onions", "jalapenos", "fries"],
    ),
    # --- Pizzas (base 30 cm) -----------------------------------------------
    product(
        "margherita", "Pizza Margherita", Category.PIZZA, 1000,
        "Sauce tomate, mozzarella et basilic frais. La classique.",
        [
            ingredient("dough", "Pâte à pizza", 1, "piece", removable=False),
            ingredient("tomato-sauce", "Sauce tomate", 80, "g", removable=False),
            ingredient("mozzarella", "Mozzarella", 100, "g"),
            ingredient("basil", "Basilic", 3, "g"),
        ],
        PIZZA_SAUCES,
        ["mozzarella", "goat-cheese", "ham", "pepperoni", "mushrooms", "olives", "fried-egg"],
    ),
    product(
        "pepperoni", "Pizza Pepperoni", Category.PIZZA, 1250,
        "Sauce tomate, mozzarella et pepperoni légèrement épicé.",
        [
            ingredient("dough", "Pâte à pizza", 1, "piece", removable=False),
            ingredient("tomato-sauce", "Sauce tomate", 80, "g", removable=False),
            ingredient("mozzarella", "Mozzarella", 100, "g"),
            ingredient("pepperoni", "Pepperoni", 60, "g"),
        ],
        PIZZA_SAUCES,
        ["mozzarella", "pepperoni", "jalapenos", "mushrooms", "olives", "fried-egg"],
    ),
    product(
        "vegetarian-pizza", "Pizza Végétarienne", Category.PIZZA, 1150,
        "Champignons, maïs et olives vertes sur base tomate et mozzarella.",
        [
            ingredient("dough", "Pâte à pizza", 1, "piece", removable=False),
            ingredient("tomato-sauce", "Sauce tomate", 80, "g", removable=False),
            ingredient("mozzarella", "Mozzarella", 80, "g"),
            ingredient("mushrooms", "Champignons", 40, "g"),
            ingredient("corn", "Maïs", 30, "g"),
            ingredient("olives", "Olives vertes", 15, "g"),
        ],
        PIZZA_SAUCES,
        ["mozzarella", "goat-cheese", "mushrooms", "olives", "fried-egg"],  # aucun extra à base de viande
    ),
    product(
        "pizza-reine", "Pizza Reine", Category.PIZZA, 1190,
        "La pizza préférée des Français : jambon, champignons frais, mozzarella et origan.",
        [
            ingredient("dough", "Pâte à pizza", 1, "piece", removable=False),
            ingredient("tomato-sauce", "Sauce tomate", 80, "g", removable=False),
            ingredient("mozzarella", "Mozzarella", 100, "g"),
            ingredient("ham", "Jambon", 60, "g"),
            ingredient("mushrooms", "Champignons", 50, "g"),
            ingredient("oregano", "Origan", 1, "g"),
        ],
        PIZZA_SAUCES,
        ["mozzarella", "goat-cheese", "ham", "mushrooms", "olives", "fried-egg"],
    ),
    # --- Wraps -------------------------------------------------------------
    product(
        "chicken-wrap", "Chicken Wrap", Category.WRAP, 750,
        "Poulet mariné façon shawarma, crudités et sauce à l'ail.",
        [
            ingredient("tortilla", "Tortilla", 1, "piece", removable=False),
            ingredient("chicken", "Poulet mariné", 120, "g", removable=False),
            ingredient("lettuce", "Salade", 20, "g"),
            ingredient("tomato", "Tomate", 25, "g"),
            ingredient("garlic-sauce", "Sauce à l'ail", 15, "g"),
        ],
        WRAP_SAUCES,
        ["grilled-chicken", "cheddar", "feta", "avocado", "jalapenos", "fries"],
    ),
    product(
        "falafel-wrap", "Falafel Wrap", Category.WRAP, 720,
        "Falafels croustillants, houmous, salade et légumes croquants.",
        [
            ingredient("tortilla", "Tortilla", 1, "piece", removable=False),
            ingredient("falafel", "Falafels", 4, "piece", removable=False),
            ingredient("hummus", "Houmous", 30, "g"),
            ingredient("lettuce", "Salade", 20, "g"),
            ingredient("cucumber", "Concombre", 20, "g"),
        ],
        WRAP_SAUCES,
        ["feta", "avocado", "jalapenos", "fries"],
    ),
    product(
        "beef-wrap", "Beef Wrap", Category.WRAP, 790,
        "Émincé de bœuf épicé, poivrons grillés, cheddar et salade.",
        [
            ingredient("tortilla", "Tortilla", 1, "piece", removable=False),
            ingredient("beef", "Émincé de bœuf", 110, "g", removable=False),
            ingredient("peppers", "Poivrons grillés", 30, "g"),
            ingredient("cheddar", "Cheddar", 20, "g"),
            ingredient("lettuce", "Salade", 20, "g"),
        ],
        WRAP_SAUCES,
        ["cheddar", "avocado", "jalapenos", "caramelized-onions", "fries"],
    ),
    # --- French tacos (galette XL pliée, grillée à la presse) ---------------
    product(
        "tacos-chicken", "Tacos Poulet", Category.FRENCH_TACOS, 850,
        "Le french tacos signature : poulet mariné, frites croustillantes et sauce fromagère maison, grillé à la presse.",
        [
            ingredient("tortilla", "Galette de blé XL", 1, "piece", removable=False),
            ingredient("chicken", "Poulet mariné grillé", 150, "g", removable=False),
            ingredient("fries", "Frites", 100, "g"),
            ingredient("cheese-sauce", "Sauce fromagère", 60, "g"),
        ],
        TACOS_SAUCES,
        TACOS_EXTRAS,
    ),
    product(
        "tacos-cordon-bleu", "Tacos Cordon Bleu", Category.FRENCH_TACOS, 890,
        "Cordon bleu doré découpé en morceaux, frites et sauce fromagère fondante.",
        [
            ingredient("tortilla", "Galette de blé XL", 1, "piece", removable=False),
            ingredient("cordon-bleu", "Cordon bleu", 1, "piece", removable=False),
            ingredient("fries", "Frites", 100, "g"),
            ingredient("cheese-sauce", "Sauce fromagère", 60, "g"),
        ],
        TACOS_SAUCES,
        TACOS_EXTRAS,
    ),
    product(
        "tacos-mixte-gratine", "Tacos Mixte Gratiné", Category.FRENCH_TACOS, 1190,
        "Deux viandes (poulet et viande hachée), frites, sauce fromagère et emmental gratiné au four.",
        [
            ingredient("tortilla", "Galette de blé XL", 1, "piece", removable=False),
            ingredient("chicken", "Poulet mariné grillé", 100, "g", removable=False),
            ingredient("ground-beef", "Viande hachée", 100, "g", removable=False),
            ingredient("fries", "Frites", 100, "g"),
            ingredient("cheese-sauce", "Sauce fromagère", 60, "g"),
            ingredient("gratin-cheese", "Emmental gratiné", 40, "g"),
        ],
        TACOS_SAUCES,
        TACOS_EXTRAS,
    ),
    # --- Sandwichs ---------------------------------------------------------
    product(
        "club-sandwich", "Club Sandwich Poulet", Category.SANDWICH, 890,
        "Trois tranches de pain de mie toasté, poulet rôti, bacon croustillant, tomate, salade et mayonnaise.",
        [
            ingredient("bread", "Pain de mie toasté", 3, "piece", removable=False),
            ingredient("chicken", "Poulet rôti", 90, "g", removable=False),
            ingredient("bacon", "Bacon grillé", 30, "g"),
            ingredient("tomato", "Tomate", 40, "g"),
            ingredient("lettuce", "Salade iceberg", 20, "g"),
            ingredient("mayonnaise", "Mayonnaise", 15, "g"),
        ],
        SANDWICH_SAUCES,
        ["cheddar", "bacon", "fried-egg", "avocado", "fries"],
    ),
    product(
        "banh-mi", "Bánh mì Porc Caramélisé", Category.SANDWICH, 850,
        "Baguette croustillante, porc caramélisé, pickles de carotte et daïkon, concombre, coriandre et piment frais.",
        [
            ingredient("baguette", "Baguette croustillante", 1, "piece", removable=False),
            ingredient("pork", "Porc caramélisé", 100, "g", removable=False),
            ingredient("pickles", "Carotte et daïkon marinés", 40, "g"),
            ingredient("cucumber", "Concombre", 25, "g"),
            ingredient("coriander", "Coriandre fraîche", 3, "g"),
            ingredient("chili", "Piment frais", 3, "g"),
            ingredient("mayonnaise", "Mayonnaise", 15, "g"),
        ],
        ["sweet-chili", "spicy-mayo", "soy-sesame", "mayonnaise"],
        ["fried-egg", "avocado", "jalapenos"],
    ),
    product(
        "philly-cheesesteak", "Philly Cheesesteak", Category.SANDWICH, 1090,
        "Pain moelleux garni de bœuf finement émincé, provolone fondu, oignons et poivrons grillés.",
        [
            ingredient("bread", "Pain hoagie", 1, "piece", removable=False),
            ingredient("beef", "Bœuf émincé", 150, "g", removable=False),
            ingredient("provolone", "Provolone fondu", 40, "g"),
            ingredient("onion", "Oignons grillés", 40, "g"),
            ingredient("peppers", "Poivrons grillés", 40, "g"),
        ],
        SANDWICH_SAUCES,
        ["cheddar", "bacon", "mushrooms", "jalapenos", "caramelized-onions", "fries"],
    ),
    # --- Poulet frit -------------------------------------------------------
    product(
        "chicken-tenders", "Tenders Croustillants ×5", Category.FRIED_CHICKEN, 790,
        "Cinq filets de poulet marinés au babeurre, panés et frits, servis avec un coleslaw maison.",
        [
            ingredient("tenders", "Filets de poulet panés", 5, "piece", removable=False),
            ingredient("coleslaw", "Coleslaw maison", 80, "g"),
        ],
        FRIED_CHICKEN_SAUCES,
        ["tender", "fries", "coleslaw", "cheddar"],
    ),
    product(
        "hot-wings", "Hot Wings ×8", Category.FRIED_CHICKEN, 890,
        "Huit ailes de poulet croustillantes nappées de sauce buffalo, bâtonnets de céleri.",
        [
            ingredient("wings", "Ailes de poulet", 8, "piece", removable=False),
            ingredient("buffalo-sauce", "Sauce buffalo piquante", 40, "g"),
            ingredient("celery", "Bâtonnets de céleri", 40, "g"),
        ],
        FRIED_CHICKEN_SAUCES,
        ["fries", "coleslaw"],
    ),
    product(
        "fried-chicken-bucket", "Bucket Poulet Frit (6 morceaux)", Category.FRIED_CHICKEN, 1490,
        "Six morceaux de poulet (pilons et hauts de cuisse) en panure épicée, frites et coleslaw. Idéal à partager.",
        [
            ingredient("chicken-pieces", "Morceaux de poulet frit", 6, "piece", removable=False),
            ingredient("fries", "Frites", 150, "g"),
            ingredient("coleslaw", "Coleslaw maison", 100, "g"),
        ],
        FRIED_CHICKEN_SAUCES,
        ["tender", "fries", "coleslaw"],
    ),
    # --- Salades -----------------------------------------------------------
    product(
        "caesar-salad", "Salade César Poulet", Category.SALAD, 990,
        "Romaine croquante, poulet grillé, parmesan, croûtons dorés et sauce César.",
        [
            ingredient("romaine", "Laitue romaine", 120, "g", removable=False),
            ingredient("chicken", "Poulet grillé", 100, "g", removable=False),
            ingredient("parmesan", "Parmesan", 20, "g"),
            ingredient("croutons", "Croûtons", 25, "g"),
            ingredient("caesar-dressing", "Sauce César", 40, "g"),
        ],
        SALAD_SAUCES,
        SALAD_EXTRAS,
    ),
    product(
        "greek-salad", "Salade Grecque", Category.SALAD, 890,
        "Tomates, concombre, poivron, oignon rouge, olives Kalamata et bloc de feta à l'origan.",
        [
            ingredient("tomato", "Tomates", 100, "g", removable=False),
            ingredient("cucumber", "Concombre", 80, "g", removable=False),
            ingredient("feta", "Feta", 60, "g"),
            ingredient("pepper", "Poivron vert", 40, "g"),
            ingredient("red-onion", "Oignon rouge", 20, "g"),
            ingredient("olives", "Olives Kalamata", 25, "g"),
            ingredient("olive-oil", "Huile d'olive", 10, "ml"),
        ],
        SALAD_SAUCES,
        SALAD_EXTRAS,
    ),
    product(
        "goat-cheese-salad", "Salade Chèvre Chaud", Category.SALAD, 1090,
        "Mesclun, toasts de chèvre gratinés, tomates cerises, cerneaux de noix et filet de miel.",
        [
            ingredient("mesclun", "Mesclun", 80, "g", removable=False),
            ingredient("goat-toasts", "Toasts de chèvre gratinés", 2, "piece", removable=False),
            ingredient("cherry-tomatoes", "Tomates cerises", 50, "g"),
            ingredient("walnuts", "Cerneaux de noix", 15, "g"),
            ingredient("honey", "Miel", 10, "g"),
            ingredient("vinaigrette", "Vinaigrette balsamique", 25, "ml"),
        ],
        SALAD_SAUCES,
        SALAD_EXTRAS,
    ),
    # --- Bowls -------------------------------------------------------------
    product(
        "salmon-poke-bowl", "Poke Bowl Saumon", Category.BOWL, 1290,
        "Riz à sushi, saumon cru mariné, avocat, edamame, mangue, concombre et wakame.",
        [
            ingredient("rice", "Riz à sushi vinaigré", 180, "g", removable=False),
            ingredient("salmon", "Saumon cru mariné", 120, "g", removable=False),
            ingredient("avocado", "Avocat", 50, "g"),
            ingredient("edamame", "Edamame", 40, "g"),
            ingredient("mango", "Mangue", 40, "g"),
            ingredient("cucumber", "Concombre", 40, "g"),
            ingredient("wakame", "Salade de wakame", 20, "g"),
            ingredient("sesame", "Graines de sésame", 3, "g"),
        ],
        ["soy-sesame", "spicy-mayo", "sweet-chili"],
        ["salmon", "avocado", "edamame", "tofu"],
    ),
    product(
        "chicken-burrito-bowl", "Burrito Bowl Poulet", Category.BOWL, 1150,
        "Riz coriandre-citron vert, poulet grillé aux épices, haricots noirs, maïs, pico de gallo, guacamole et crème.",
        [
            ingredient("rice", "Riz coriandre et citron vert", 160, "g", removable=False),
            ingredient("chicken", "Poulet grillé aux épices", 120, "g", removable=False),
            ingredient("black-beans", "Haricots noirs", 70, "g"),
            ingredient("corn", "Maïs grillé", 40, "g"),
            ingredient("pico-de-gallo", "Pico de gallo", 50, "g"),
            ingredient("guacamole", "Guacamole", 50, "g"),
            ingredient("sour-cream", "Crème aigre", 30, "g"),
        ],
        ["chipotle", "harissa", "spicy-mayo"],
        ["grilled-chicken", "avocado", "cheddar", "jalapenos", "fried-egg"],
    ),
    product(
        "tofu-buddha-bowl", "Buddha Bowl Tofu", Category.BOWL, 1090,
        "Bowl 100 % végétal : riz complet, tofu grillé, avocat, edamame, radis, poivron et pousses de soja.",
        [
            ingredient("rice", "Riz complet", 150, "g", removable=False),
            ingredient("tofu", "Tofu grillé", 100, "g", removable=False),
            ingredient("avocado", "Avocat", 50, "g"),
            ingredient("edamame", "Edamame", 40, "g"),
            ingredient("radish", "Radis", 30, "g"),
            ingredient("pepper", "Poivron jaune", 30, "g"),
            ingredient("bean-sprouts", "Pousses de soja", 30, "g"),
            ingredient("chili", "Piment rouge", 2, "g"),
        ],
        ["soy-sesame", "sweet-chili"],
        ["tofu", "avocado", "edamame"],
    ),
    # --- Desserts ----------------------------------------------------------
    product(
        "chocolate-brownie", "Brownie Chocolat Noir", Category.DESSERT, 390,
        "Brownie fondant au chocolat noir 70 %, cuit sur place chaque matin.",
        [
            ingredient("brownie", "Brownie au chocolat noir", 90, "g", removable=False),
            ingredient("chocolate-chips", "Pépites de chocolat", 10, "g"),
        ],
        DESSERT_SAUCES,
        DESSERT_EXTRAS,
    ),
    product(
        "new-york-cheesecake", "Cheesecake New-Yorkais", Category.DESSERT, 490,
        "Cheesecake crémeux à la vanille sur une base sablée croustillante.",
        [
            ingredient("cheesecake", "Crème au fromage vanillée", 110, "g", removable=False),
            ingredient("biscuit-base", "Base sablée", 30, "g", removable=False),
        ],
        DESSERT_SAUCES,
        DESSERT_EXTRAS,
    ),
    product(
        "tiramisu", "Tiramisu Maison", Category.DESSERT, 450,
        "Mascarpone onctueux, biscuits imbibés de café et cacao amer.",
        [
            ingredient("mascarpone", "Crème mascarpone", 70, "g", removable=False),
            ingredient("biscuits", "Biscuits imbibés de café", 40, "g", removable=False),
            ingredient("cocoa", "Cacao en poudre", 3, "g"),
        ],
        ["chocolate-sauce", "salted-caramel"],
        ["whipped-cream", "hazelnuts"],
    ),
]
