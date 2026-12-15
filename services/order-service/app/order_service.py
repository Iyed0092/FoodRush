"""
Logique métier de l'Order Service : valider les choix du client, calculer
les prix côté serveur, puis enregistrer la commande.

Les prix ne viennent JAMAIS du client : ils sont lus dans le Catalogue (gRPC)
au moment de la commande, puis copiés dans la commande (snapshot). Si le
Catalogue change un prix plus tard, les commandes existantes ne changent pas.
"""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import (
    OrderItemBeverageRow,
    OrderItemExtraRow,
    OrderItemRemovedIngredientRow,
    OrderItemRow,
    OrderItemSauceRow,
    OrderRow,
    OutboxEventRow,
)
from app.schemas import (
    ItemRequest,
    OptionChoice,
    Order,
    OrderItem,
    OrderStatus,
    SelectedBaseProduct,
    SelectedBeverage,
    SelectedExtra,
    SelectedSauce,
)


class InvalidOrderError(Exception):
    """Commande refusée. Le message (en français) explique pourquoi au client."""


# --- Validation d'un produit personnalisé -----------------------------------
# `product` est la réponse GetProduct du Catalogue : le produit, sa recette,
# les sauces et extras proposés avec lui, et les boissons.


def check_removed_ingredients(removed_ids: list[str], product) -> None:
    if len(removed_ids) != len(set(removed_ids)):
        raise InvalidOrderError("Un même ingrédient ne peut pas être retiré deux fois.")

    recipe = {ingredient.id: ingredient for ingredient in product.product.ingredients}
    for ingredient_id in removed_ids:
        ingredient = recipe.get(ingredient_id)
        if ingredient is None:
            raise InvalidOrderError(f"L'ingrédient « {ingredient_id} » ne fait pas partie de {product.product.name}.")
        if not ingredient.removable:
            raise InvalidOrderError(f"L'ingrédient « {ingredient.name} » ne peut pas être retiré.")


def option_price(choice: OptionChoice, available_options, kind: str) -> int:
    """Vérifie une sauce, un extra ou une boisson, et renvoie le prix ACTUEL d'une portion."""
    option = next((option for option in available_options if option.id == choice.id), None)
    if option is None:
        raise InvalidOrderError(f"{kind} « {choice.id} » non disponible pour ce produit.")
    if choice.quantity > option.max_quantity:
        raise InvalidOrderError(f"{kind} « {option.name} » : {option.max_quantity} portion(s) maximum.")
    return option.price_cents


def check_no_duplicates(choices: list[OptionChoice], kind: str) -> None:
    ids = [choice.id for choice in choices]
    if len(ids) != len(set(ids)):
        raise InvalidOrderError(f"{kind} choisi(e) deux fois : regroupez les portions dans une seule quantité.")


# --- Calcul des prix ------------------------------------------------------------


def customized_unit_price(
    base_product: SelectedBaseProduct,
    extras: list[SelectedExtra],
    sauces: list[SelectedSauce],
    beverage: SelectedBeverage | None,
) -> int:
    """Prix d'UN produit personnalisé = produit de base + extras + sauces + boisson.
    Les ingrédients retirés ne changent pas le prix."""
    return (
        base_product.unit_price_cents
        + sum(extra.quantity * extra.unit_price_cents for extra in extras)
        + sum(sauce.quantity * sauce.unit_price_cents for sauce in sauces)
        + (beverage.quantity * beverage.unit_price_cents if beverage else 0)
    )


def build_order_item(request: ItemRequest, product) -> OrderItem:
    """Transforme une demande validée en ligne de commande avec prix figés."""
    if product is None:
        raise InvalidOrderError(f"Produit inconnu : {request.base_product_id}")

    check_removed_ingredients(request.removed_ingredient_ids, product)
    check_no_duplicates(request.extras, "Extra")
    check_no_duplicates(request.sauces, "Sauce")

    base_product = SelectedBaseProduct(
        base_product_id=request.base_product_id,
        quantity=request.quantity,
        unit_price_cents=product.product.base_price_cents,
    )
    extras = [
        SelectedExtra(extra_id=c.id, quantity=c.quantity, unit_price_cents=option_price(c, product.extras, "Extra"))
        for c in request.extras
    ]
    sauces = [
        SelectedSauce(sauce_id=c.id, quantity=c.quantity, unit_price_cents=option_price(c, product.sauces, "Sauce"))
        for c in request.sauces
    ]
    beverage = None
    if request.beverage is not None:
        choice = request.beverage
        price = option_price(choice, product.beverages, "Boisson")
        beverage = SelectedBeverage(beverage_id=choice.id, quantity=choice.quantity, unit_price_cents=price)

    unit_price = customized_unit_price(base_product, extras, sauces, beverage)
    return OrderItem(
        id=str(uuid4()),
        base_product=base_product,
        removed_ingredient_ids=request.removed_ingredient_ids,
        extras=extras,
        sauces=sauces,
        beverage=beverage,
        total_price_cents=unit_price * base_product.quantity,
    )


# --- Conversions Pydantic <-> lignes SQLAlchemy ---------------------------------


def to_row(order: Order) -> OrderRow:
    return OrderRow(
        id=order.id,
        status=order.status.value,
        total_price_cents=order.total_price_cents,
        created_at=order.created_at,
        items=[
            OrderItemRow(
                id=item.id,
                position=position,
                base_product_id=item.base_product.base_product_id,
                quantity=item.base_product.quantity,
                unit_price_cents=item.base_product.unit_price_cents,
                total_price_cents=item.total_price_cents,
                removed_ingredients=[
                    OrderItemRemovedIngredientRow(ingredient_id=ingredient_id)
                    for ingredient_id in item.removed_ingredient_ids
                ],
                extras=[OrderItemExtraRow(**extra.model_dump()) for extra in item.extras],
                sauces=[OrderItemSauceRow(**sauce.model_dump()) for sauce in item.sauces],
                beverage=OrderItemBeverageRow(**item.beverage.model_dump()) if item.beverage else None,
            )
            for position, item in enumerate(order.items)
        ],
    )


def to_order(row: OrderRow) -> Order:
    return Order(
        id=row.id,
        status=OrderStatus(row.status),
        total_price_cents=row.total_price_cents,
        created_at=row.created_at,
        items=[
            OrderItem(
                id=item.id,
                base_product=SelectedBaseProduct(
                    base_product_id=item.base_product_id,
                    quantity=item.quantity,
                    unit_price_cents=item.unit_price_cents,
                ),
                removed_ingredient_ids=[removed.ingredient_id for removed in item.removed_ingredients],
                extras=[SelectedExtra.model_validate(extra) for extra in item.extras],
                sauces=[SelectedSauce.model_validate(sauce) for sauce in item.sauces],
                beverage=SelectedBeverage.model_validate(item.beverage) if item.beverage else None,
                total_price_cents=item.total_price_cents,
            )
            for item in row.items
        ],
    )


# --- Le service -------------------------------------------------------------------


class OrderService:
    def __init__(self, session: Session, catalog):
        """`catalog` fournit get_product(product_id) : le vrai CatalogClient (gRPC),
        ou un faux catalogue dans les tests unitaires."""
        self.session = session
        self.catalog = catalog

    def create_order(self, requests: list[ItemRequest]) -> Order:
        if not requests:
            raise InvalidOrderError("La commande est vide.")

        products = {}  # un seul appel au Catalogue par produit différent
        items = []
        for request in requests:
            if request.base_product_id not in products:
                products[request.base_product_id] = self.catalog.get_product(request.base_product_id)
            items.append(build_order_item(request, products[request.base_product_id]))

        order = Order(
            id=str(uuid4()),
            items=items,
            total_price_cents=sum(item.total_price_cents for item in items),
            status=OrderStatus.AWAITING_PAYMENT,
            created_at=datetime.now(timezone.utc),
        )

        # Une seule transaction : la commande, toutes ses lignes et l'événement à publier
        # sont enregistrés ensemble, ou rien du tout (rollback automatique en cas d'erreur).
        self.session.add(to_row(order))
        self.session.add(
            OutboxEventRow(
                id=str(uuid4()),
                event_type="order.created",
                order_id=order.id,
                amount_cents=order.total_price_cents,
                occurred_at=order.created_at,
            )
        )
        self.session.commit()
        return order

    def get_order(self, order_id: str) -> Order | None:
        row = self.session.get(OrderRow, order_id)
        return to_order(row) if row else None

    def set_payment_result(self, order_id: str, status: OrderStatus) -> bool:
        """Applique un résultat de paiement. Renvoie False si rien n'a changé.

          AWAITING_PAYMENT -> PAID ou PAYMENT_FAILED
          PAYMENT_FAILED   -> PAID (nouvel essai réussi)

        Idempotent : une commande payée (ou inconnue) n'est jamais modifiée."""
        previous = [OrderStatus.AWAITING_PAYMENT.value]
        if status is OrderStatus.PAID:
            previous.append(OrderStatus.PAYMENT_FAILED.value)
        result = self.session.execute(
            update(OrderRow)
            .where(OrderRow.id == order_id, OrderRow.status.in_(previous))
            .values(status=status.value)
        )
        self.session.commit()
        return result.rowcount == 1
