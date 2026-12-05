"""
Serveur gRPC du Catalog Service.

Rôle de ce fichier : traduire les messages Protocol Buffers (catalog.proto)
en appels à CatalogService, puis traduire les objets Pydantic en messages
Protocol Buffers. Il ne contient pas de logique métier ni de SQL.
"""

import logging
from concurrent import futures

import grpc
from sqlalchemy.exc import SQLAlchemyError

from app.catalog_service import CatalogService
from app.database import SessionLocal
from app.generated import catalog_pb2, catalog_pb2_grpc
from app.schemas import BasicProduct, Category

logger = logging.getLogger("catalog.grpc")


# --- Conversions Pydantic <-> Protocol Buffers -------------------------------
# Les noms de l'enum proto (BURGER, PIZZA, ...) sont identiques aux valeurs
# de l'enum Python : on convertit donc simplement par le nom.


def to_proto_category(category: Category) -> int:
    return catalog_pb2.Category.Value(category.value)


def from_proto_category(value: int) -> Category:
    """Lève ValueError si la valeur est inconnue ou CATEGORY_UNSPECIFIED."""
    return Category(catalog_pb2.Category.Name(value))


def to_proto_product(product: BasicProduct) -> catalog_pb2.Product:
    return catalog_pb2.Product(
        id=product.id,
        name=product.name,
        category=to_proto_category(product.category),
        base_price_cents=product.base_price_cents,
        image_url=product.image_url,
        description=product.description,
        ingredients=[catalog_pb2.Ingredient(**item.model_dump()) for item in product.ingredients],
    )


# --- Implémentation du service défini dans catalog.proto ---------------------


class CatalogGrpcServicer(catalog_pb2_grpc.CatalogServiceServicer):
    """Chaque méthode correspond à un `rpc` du fichier .proto."""

    def ListCategories(self, request, context):
        with SessionLocal() as session:
            categories = CatalogService(session).list_categories()

        logger.info("ListCategories -> %d catégories", len(categories))
        return catalog_pb2.ListCategoriesResponse(
            categories=[to_proto_category(category) for category in categories]
        )

    def ListProductsByCategory(self, request, context):
        try:
            category = from_proto_category(request.category)
        except ValueError:
            # context.abort() arrête l'appel et renvoie un code d'erreur gRPC au client.
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Categorie inconnue ou absente.")

        try:
            with SessionLocal() as session:
                products = CatalogService(session).list_products_by_category(category)
        except SQLAlchemyError:
            logger.exception("Erreur PostgreSQL")
            context.abort(grpc.StatusCode.UNAVAILABLE, "Base de donnees indisponible.")

        logger.info("ListProductsByCategory(%s) -> %d produits", category.value, len(products))
        return catalog_pb2.ListProductsByCategoryResponse(
            products=[to_proto_product(product) for product in products]
        )

    def GetProduct(self, request, context):
        try:
            with SessionLocal() as session:
                details = CatalogService(session).get_product_details(request.product_id)
        except SQLAlchemyError:
            logger.exception("Erreur PostgreSQL")
            context.abort(grpc.StatusCode.UNAVAILABLE, "Base de donnees indisponible.")

        if details is None:
            context.abort(grpc.StatusCode.NOT_FOUND, f"Produit inconnu : {request.product_id}")

        logger.info(
            "GetProduct(%s) -> %d sauces, %d extras, %d boissons",
            request.product_id, len(details.sauces), len(details.extras), len(details.beverages),
        )
        # Les champs Pydantic portent les mêmes noms que les champs proto : ** suffit.
        return catalog_pb2.GetProductResponse(
            product=to_proto_product(details.product),
            sauces=[catalog_pb2.Sauce(**sauce.model_dump()) for sauce in details.sauces],
            extras=[catalog_pb2.Extra(**extra.model_dump()) for extra in details.extras],
            beverages=[catalog_pb2.Beverage(**beverage.model_dump()) for beverage in details.beverages],
        )


def create_grpc_server(port: int) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    catalog_pb2_grpc.add_CatalogServiceServicer_to_server(CatalogGrpcServicer(), server)
    server.add_insecure_port(f"[::]:{port}")
    return server
