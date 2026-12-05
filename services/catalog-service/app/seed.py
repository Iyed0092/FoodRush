"""
Mise à jour du schéma puis insertion des données de démonstration (demo_data.py).

Exécuté automatiquement au démarrage du service (voir main.py),
ou manuellement avec :  python -m app.seed

Règle : le seed AJOUTE uniquement ce qui manque. Une ligne déjà présente
n'est jamais modifiée ni supprimée. Si un prix a été changé dans la base,
il reste donc changé après un redémarrage, et il n'y a jamais de doublons.
"""

from sqlalchemy.orm import Session

from app.database import SessionLocal, upgrade_schema
from app.demo_data import BEVERAGES, DEMO_PRODUCTS, EXTRAS, SAUCES
from app.models import BeverageRow, ExtraRow, IngredientRow, ProductRow, SauceRow
from app.schemas import BasicProduct


def to_row(product: BasicProduct) -> ProductRow:
    """Convertit un objet métier Pydantic en ligne SQLAlchemy (avec sa recette)."""
    return ProductRow(
        **product.model_dump(exclude={"ingredients"}),
        ingredients=[
            IngredientRow(product_id=product.id, position=position, **item.model_dump())
            for position, item in enumerate(product.ingredients)
        ],
    )


def insert_missing_data(session: Session) -> None:
    # 1) Les options (sauces, extras, boissons).
    for options, row_class in [(SAUCES, SauceRow), (EXTRAS, ExtraRow), (BEVERAGES, BeverageRow)]:
        for option in options:
            if session.get(row_class, option.id) is None:
                session.add(row_class(**option.model_dump()))
    session.flush()  # rend les nouvelles options visibles pour session.get() ci-dessous

    # 2) Les produits avec leur recette, puis les liens "option proposée avec ce produit".
    for demo in DEMO_PRODUCTS:
        product = session.get(ProductRow, demo.product.id)
        if product is None:
            product = to_row(demo.product)
            session.add(product)

        for sauce_id in demo.sauce_ids:
            sauce = session.get(SauceRow, sauce_id)
            if sauce not in product.sauces:
                product.sauces.append(sauce)
        for extra_id in demo.extra_ids:
            extra = session.get(ExtraRow, extra_id)
            if extra not in product.extras:
                product.extras.append(extra)

    session.commit()


def init_database() -> None:
    upgrade_schema()  # crée ou fait évoluer les tables (migrations Alembic)
    with SessionLocal() as session:
        insert_missing_data(session)


if __name__ == "__main__":
    init_database()
    print(f"{len(DEMO_PRODUCTS)} produits présents dans PostgreSQL.")
