"""
Logique métier de l'Admin Service : enregistrer les ventes, puis calculer les
statistiques de chaque produit (unités vendues, chiffre d'affaires, dépenses, bénéfice).

Une VENTE = un produit d'une commande PAYÉE. Le chiffre d'affaires vient des prix
figés par l'Order Service ; les dépenses, des coûts unitaires de l'Admin Service.
Les deux sont copiés dans sale_lines au moment de la vente (snapshot) : si un prix
ou un coût change plus tard, les ventes passées ne changent pas.
"""

import unicodedata
from datetime import datetime, timezone

from sqlalchemy import distinct, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.cost_data import DEFAULT_COST_RATIO
from app.generated import catalog_pb2, order_pb2
from app.models import SaleLineRow, SoldOrderRow, UnitCostRow
from app.schemas import ItemType, ProductSales, ProductSort, ProductStats, SaleLine, SalesTotals

# (type, identifiant) -> coût d'une unité ou d'une portion
Costs = dict[tuple[str, str], int]


# --- Dépenses d'une ligne vendue ---------------------------------------------------


def unit_cost(costs: Costs, item_type: ItemType, item_id: str, unit_price_cents: int) -> int:
    """Coût connu, sinon estimé à DEFAULT_COST_RATIO du prix de vente (élément ajouté
    au Catalogue sans coût renseigné) : la vente est enregistrée quand même."""
    known = costs.get((item_type.value, item_id))
    return known if known is not None else round(unit_price_cents * DEFAULT_COST_RATIO)


def to_sale_line(item: order_pb2.OrderItem, costs: Costs) -> SaleLine:
    """Même formule que le prix de l'Order Service, avec les coûts à la place des prix :
    dépenses = (produit + extras + sauces + boisson) × nombre de produits identiques."""
    base = item.base_product
    one_product = (
        unit_cost(costs, ItemType.PRODUCT, base.base_product_id, base.unit_price_cents)
        + sum(e.quantity * unit_cost(costs, ItemType.EXTRA, e.extra_id, e.unit_price_cents) for e in item.extras)
        + sum(s.quantity * unit_cost(costs, ItemType.SAUCE, s.sauce_id, s.unit_price_cents) for s in item.sauces)
    )
    if item.HasField("beverage"):
        beverage = item.beverage
        one_product += beverage.quantity * unit_cost(
            costs, ItemType.BEVERAGE, beverage.beverage_id, beverage.unit_price_cents
        )
    return SaleLine(
        product_id=base.base_product_id,
        quantity=base.quantity,
        revenue_cents=item.total_price_cents,
        cost_cents=one_product * base.quantity,
    )


# --- Tri des produits -----------------------------------------------------------------


def name_key(name: str) -> str:
    """"Bánh mì" se range avec les B : on compare sans accents ni majuscules."""
    return unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().casefold()


SORT_KEYS = {
    ProductSort.MOST_SOLD: lambda p: (-p.sold_quantity, name_key(p.name)),
    ProductSort.NAME: lambda p: name_key(p.name),
    ProductSort.PRICE_DESC: lambda p: (-p.base_price_cents, name_key(p.name)),
    ProductSort.PRICE_ASC: lambda p: (p.base_price_cents, name_key(p.name)),
    ProductSort.MOST_PROFIT: lambda p: (-p.profit_cents, name_key(p.name)),
    ProductSort.MOST_REVENUE: lambda p: (-p.revenue_cents, name_key(p.name)),
    # Un produit jamais vendu n'a pas de marge : il passe après tous les autres.
    ProductSort.BEST_MARGIN: lambda p: (p.revenue_cents == 0, -p.margin_percent, name_key(p.name)),
}


def sort_products(products: list[ProductStats], sort: ProductSort) -> list[ProductStats]:
    return sorted(products, key=SORT_KEYS[sort])


def to_product_stats(product: catalog_pb2.Product, sales: ProductSales) -> ProductStats:
    return ProductStats(
        product_id=product.id,
        name=product.name,
        category=catalog_pb2.Category.Name(product.category),
        image_url=product.image_url,
        base_price_cents=product.base_price_cents,
        **sales.model_dump(),
    )


# --- Le service -------------------------------------------------------------------------


class AdminService:
    def __init__(self, session: Session):
        self.session = session

    def load_costs(self) -> Costs:
        rows = self.session.execute(select(UnitCostRow.item_type, UnitCostRow.item_id, UnitCostRow.cost_cents))
        return {(item_type, item_id): cost for item_type, item_id, cost in rows}

    def is_recorded(self, order_id: str) -> bool:
        return self.session.get(SoldOrderRow, order_id) is not None

    def record_paid_order(self, order: order_pb2.Order, paid_at: datetime) -> bool:
        """Enregistre les ventes d'une commande payée, en une transaction.
        Renvoie False si elle l'était déjà (événement reçu deux fois)."""
        if self.is_recorded(order.id):
            return False
        costs = self.load_costs()
        lines = [to_sale_line(item, costs) for item in order.items]
        self.session.add(
            SoldOrderRow(
                order_id=order.id,
                paid_at=paid_at,
                recorded_at=datetime.now(timezone.utc),
                lines=[SaleLineRow(position=position, **line.model_dump()) for position, line in enumerate(lines)],
            )
        )
        try:
            self.session.commit()
        except IntegrityError:  # une autre instance vient de l'enregistrer (clé primaire)
            self.session.rollback()
            return False
        return True

    def sales_by_product(self, product_ids: list[str]) -> dict[str, ProductSales]:
        rows = self.session.execute(
            select(
                SaleLineRow.product_id,
                func.sum(SaleLineRow.quantity),
                func.sum(SaleLineRow.revenue_cents),
                func.sum(SaleLineRow.cost_cents),
            )
            .where(SaleLineRow.product_id.in_(product_ids))
            .group_by(SaleLineRow.product_id)
        )
        return {
            product_id: ProductSales(sold_quantity=quantity, revenue_cents=revenue, cost_cents=cost)
            for product_id, quantity, revenue, cost in rows
        }

    def count_paid_orders(self, product_ids: list[str]) -> int:
        query = select(func.count(distinct(SaleLineRow.order_id))).where(SaleLineRow.product_id.in_(product_ids))
        return self.session.scalar(query) or 0

    def product_stats(
        self, products: list[catalog_pb2.Product], sort: ProductSort
    ) -> tuple[list[ProductStats], SalesTotals]:
        """Les produits du Catalogue, complétés par leurs ventes, triés ; et leurs totaux."""
        product_ids = [product.id for product in products]
        sales = self.sales_by_product(product_ids)
        stats = [to_product_stats(product, sales.get(product.id, ProductSales())) for product in products]
        totals = SalesTotals(
            paid_orders=self.count_paid_orders(product_ids),
            sold_quantity=sum(p.sold_quantity for p in stats),
            revenue_cents=sum(p.revenue_cents for p in stats),
            cost_cents=sum(p.cost_cents for p in stats),
        )
        return sort_products(stats, sort), totals
