"""
Serveur gRPC de l'Order Service.

Rôle de ce fichier : traduire les messages Protocol Buffers (order.proto)
en objets Pydantic, appeler OrderService, puis traduire le résultat en
messages Protocol Buffers. Il traduit aussi les erreurs en codes gRPC.
"""

import logging
from concurrent import futures

import grpc
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.catalog_client import CatalogClient
from app.database import SessionLocal
from app.generated import order_pb2, order_pb2_grpc
from app.order_service import InvalidOrderError, OrderService
from app.schemas import ItemRequest, OptionChoice, Order

logger = logging.getLogger("order.grpc")


# --- Conversions Protocol Buffers <-> Pydantic -------------------------------


def to_choice(message) -> OptionChoice:
    return OptionChoice(id=message.id, quantity=message.quantity)


def from_proto_item(message) -> ItemRequest:
    return ItemRequest(
        base_product_id=message.base_product_id,
        quantity=message.quantity,
        removed_ingredient_ids=list(message.removed_ingredient_ids),
        extras=[to_choice(choice) for choice in message.extras],
        sauces=[to_choice(choice) for choice in message.sauces],
        # HasField : la boisson est un champ facultatif (absent = pas de boisson).
        beverage=to_choice(message.beverage) if message.HasField("beverage") else None,
    )


def to_proto_order(order: Order) -> order_pb2.Order:
    # Les noms des champs Pydantic et proto sont identiques : ** suffit pour les options.
    return order_pb2.Order(
        id=order.id,
        total_price_cents=order.total_price_cents,
        status=order_pb2.OrderStatus.Value(order.status.value),
        created_at=order.created_at.isoformat(),
        items=[
            order_pb2.OrderItem(
                id=item.id,
                base_product=order_pb2.SelectedBaseProduct(**item.base_product.model_dump()),
                removed_ingredient_ids=item.removed_ingredient_ids,
                extras=[order_pb2.SelectedExtra(**extra.model_dump()) for extra in item.extras],
                sauces=[order_pb2.SelectedSauce(**sauce.model_dump()) for sauce in item.sauces],
                beverage=order_pb2.SelectedBeverage(**item.beverage.model_dump()) if item.beverage else None,
                total_price_cents=item.total_price_cents,
            )
            for item in order.items
        ],
    )


# --- Implémentation du service défini dans order.proto -----------------------


class OrderGrpcServicer(order_pb2_grpc.OrderServiceServicer):
    def __init__(self, catalog: CatalogClient):
        self.catalog = catalog

    def CreateOrder(self, request, context):
        try:
            item_requests = [from_proto_item(item) for item in request.items]
            with SessionLocal() as session:
                order = OrderService(session, self.catalog).create_order(item_requests)
        except InvalidOrderError as error:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(error))
        except ValidationError as error:  # ex. quantité nulle ou négative
            first = error.errors()[0]
            field = ".".join(str(part) for part in first["loc"])
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, f"Valeur invalide pour « {field} » : {first['msg']}")
        except grpc.RpcError:
            logger.exception("Catalog Service injoignable")
            context.abort(grpc.StatusCode.UNAVAILABLE, "Catalog Service indisponible, réessayez plus tard.")
        except SQLAlchemyError:
            logger.exception("Erreur PostgreSQL")
            context.abort(grpc.StatusCode.UNAVAILABLE, "Base de données des commandes indisponible.")

        logger.info(
            "CreateOrder -> commande %s : %d ligne(s), total %d centimes",
            order.id, len(order.items), order.total_price_cents,
        )
        return order_pb2.CreateOrderResponse(order=to_proto_order(order))

    def GetOrder(self, request, context):
        try:
            with SessionLocal() as session:
                order = OrderService(session, self.catalog).get_order(request.order_id)
        except SQLAlchemyError:
            logger.exception("Erreur PostgreSQL")
            context.abort(grpc.StatusCode.UNAVAILABLE, "Base de données des commandes indisponible.")

        if order is None:
            context.abort(grpc.StatusCode.NOT_FOUND, f"Commande inconnue : {request.order_id}")

        logger.info("GetOrder(%s) -> %d ligne(s)", order.id, len(order.items))
        return order_pb2.GetOrderResponse(order=to_proto_order(order))


def create_grpc_server(port: int) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    order_pb2_grpc.add_OrderServiceServicer_to_server(OrderGrpcServicer(CatalogClient()), server)
    server.add_insecure_port(f"[::]:{port}")
    return server
