
from app.schemas import ProductConfiguration


PRODUCT_CONFIGURATIONS = {

    "chicken-burger": ProductConfiguration(

        product_id="chicken-burger",

        ingredients=[
            {
                "id": "bread",
                "name": "Pain burger",
                "quantity": 1,
                "unit": "piece",
                "removable": False
            },
            {
                "id": "chicken",
                "name": "Poulet",
                "quantity": 130,
                "unit": "g",
                "removable": False
            },
            {
                "id": "tomato",
                "name": "Tomate",
                "quantity": 30,
                "unit": "g",
                "removable": True
            },
            {
                "id": "lettuce",
                "name": "Salade",
                "quantity": 25,
                "unit": "g",
                "removable": True
            },
            {
                "id": "mayonnaise",
                "name": "Mayonnaise incluse",
                "quantity": 15,
                "unit": "g",
                "removable": True
            }
        ],

        extras=[
            {
                "id": "cheddar",
                "name": "Extra cheddar",
                "price_cents": 100
            },
            {
                "id": "bacon",
                "name": "Bacon",
                "price_cents": 150
            },
            {
                "id": "extra-chicken",
                "name": "Poulet supplémentaire",
                "price_cents": 250
            }
        ],

        sauces=[
            {"id": "ketchup", "name": "Ketchup"},
            {"id": "mayo", "name": "Mayonnaise"},
            {"id": "algerienne", "name": "Algérienne"}
        ],

        free_sauce_portions=2,
        extra_sauce_price_cents=25,

        menu={
            "supplement_cents": 400,
            "sides": [
                {"id": "fries", "name": "Frites"},
                {"id": "potatoes", "name": "Potatoes"}
            ],
            "drinks": [
                {"id": "cola", "name": "Cola"},
                {"id": "water", "name": "Eau"},
                {"id": "ice-tea", "name": "Ice Tea"}
            ]
        }
    )
}
