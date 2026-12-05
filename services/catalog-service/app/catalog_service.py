"""
Logique métier du catalogue.

CatalogService ne connaît ni gRPC ni React : il lit PostgreSQL (via une
session SQLAlchemy) et renvoie des objets Pydantic. On peut donc le tester
et le réutiliser indépendamment du moyen de communication.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BeverageRow, ProductRow
from app.schemas import Beverage, BasicProduct, Category, Extra, ProductDetails, Sauce


class CatalogService:
    def __init__(self, session: Session):
        self.session = session

    def list_categories(self) -> list[Category]:
        """Les catégories sont définies par l'enum Category."""
        return list(Category)

    def list_products_by_category(self, category: Category) -> list[BasicProduct]:
        query = (
            select(ProductRow)
            .where(ProductRow.category == category)
            .order_by(ProductRow.base_price_cents)
        )
        rows = self.session.scalars(query).all()
        # Conversion "ligne SQL" -> "objet métier" grâce à from_attributes=True.
        return [BasicProduct.model_validate(row) for row in rows]

    def get_product_details(self, product_id: str) -> ProductDetails | None:
        """Le produit, sa recette et ses options, ou None si l'identifiant est inconnu."""
        row = self.session.get(ProductRow, product_id)
        if row is None:
            return None

        beverages = self.session.scalars(select(BeverageRow).order_by(BeverageRow.price_cents)).all()
        return ProductDetails(
            product=BasicProduct.model_validate(row),
            sauces=[Sauce.model_validate(sauce) for sauce in row.sauces],
            extras=[Extra.model_validate(extra) for extra in row.extras],
            beverages=[Beverage.model_validate(beverage) for beverage in beverages],
        )
