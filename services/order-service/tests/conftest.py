"""Outils partagés par les tests de l'Order Service."""

import pytest

from app.database import SessionLocal
from app.generated import catalog_pb2
from app.models import OrderRow, OutboxEventRow


class FakeCatalog:
    """Remplace le Catalog Service dans les tests unitaires : get_product() renvoie
    des réponses GetProduct écrites à la main (mêmes messages que le vrai service)."""

    def __init__(self):
        cola = catalog_pb2.Beverage(id="cola", name="Cola", quantity=330, unit="ml", price_cents=250, max_quantity=4)
        self.products = {
            "chicken-burger": catalog_pb2.GetProductResponse(
                product=catalog_pb2.Product(
                    id="chicken-burger",
                    name="Chicken Burger",
                    base_price_cents=850,
                    ingredients=[
                        catalog_pb2.Ingredient(id="bread", name="Pain burger", quantity=1, unit="piece", removable=False),
                        catalog_pb2.Ingredient(id="chicken", name="Poulet", quantity=130, unit="g", removable=False),
                        catalog_pb2.Ingredient(id="tomato", name="Tomate", quantity=30, unit="g", removable=True),
                        catalog_pb2.Ingredient(id="lettuce", name="Salade", quantity=25, unit="g", removable=True),
                    ],
                ),
                sauces=[
                    catalog_pb2.Sauce(id="mayonnaise", name="Mayonnaise", quantity=25, unit="ml", price_cents=30, max_quantity=3),
                    catalog_pb2.Sauce(id="algerian", name="Sauce algérienne", quantity=25, unit="ml", price_cents=50, max_quantity=3),
                ],
                extras=[
                    catalog_pb2.Extra(id="cheddar", name="Cheddar", quantity=30, unit="g", price_cents=100, max_quantity=3),
                    catalog_pb2.Extra(id="bacon", name="Bacon grillé", quantity=30, unit="g", price_cents=150, max_quantity=2),
                ],
                beverages=[cola],
            ),
            "brownie": catalog_pb2.GetProductResponse(
                product=catalog_pb2.Product(id="brownie", name="Brownie", base_price_cents=390),
                beverages=[cola],
            ),
        }

    def get_product(self, product_id: str):
        return self.products.get(product_id)


@pytest.fixture
def catalog():
    return FakeCatalog()


@pytest.fixture
def created_order_ids():
    """Liste où chaque test note les commandes qu'il crée : elles sont supprimées à la fin du test."""
    order_ids = []
    yield order_ids
    with SessionLocal() as session:
        for order_id in order_ids:
            session.query(OutboxEventRow).filter_by(order_id=order_id).delete()
            row = session.get(OrderRow, order_id)
            if row is not None:
                session.delete(row)  # les lignes liées suivent (cascade)
        session.commit()
