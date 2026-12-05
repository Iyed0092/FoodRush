
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.schemas import ProductConfiguration
from app.catalog_data import PRODUCT_CONFIGURATIONS

app = FastAPI(title="FoodRush - Catalog Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# Données temporaires pour commencer
categories = [
    {"id": "burger", "name": "Burgers"},
    {"id": "pizza", "name": "Pizzas"},
    {"id": "wrap", "name": "Wraps"},
    {"id": "tortilla", "name": "Tortillas"}
]

products = [
    {
        "id": "chicken-burger",
        "name": "Chicken Burger",
        "category_id": "burger",
        "base_price_cents": 850
    },
    {
        "id": "beef-burger",
        "name": "Beef Burger",
        "category_id": "burger",
        "base_price_cents": 950
    },
    {
        "id": "margherita",
        "name": "Margherita",
        "category_id": "pizza",
        "base_price_cents": 1000
    }
]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/categories")
def get_categories():
    return categories


@app.get("/products")
def get_products(category: str | None = None):
    if category:
        return [
            p for p in products
            if p["category_id"] == category
        ]

    return products


@app.get("/products/{product_id}")
def get_product(product_id: str):
    for product in products:
        if product["id"] == product_id:
            return product

    raise HTTPException(
        status_code=404,
        detail="Product not found"
    )


@app.get(
    "/products/{product_id}/configuration",
    response_model=ProductConfiguration
)
def get_product_configuration(product_id: str):

    configuration = PRODUCT_CONFIGURATIONS.get(product_id)

    if configuration is None:
        raise HTTPException(
            status_code=404,
            detail="Product configuration not found"
        )

    return configuration
