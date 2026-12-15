"""
Serveur gRPC de l'Admin Service.

Rôle de ce fichier : traduire les messages Protocol Buffers (admin.proto),
appeler le Catalogue et AdminService, et traduire les erreurs en codes gRPC.
"""

import logging
from concurrent import futures

import grpc
from sqlalchemy.exc import SQLAlchemyError

from app.admin_service import AdminService
from app.clients import CatalogClient
from app.database import SessionLocal
from app.generated import admin_pb2, admin_pb2_grpc, catalog_pb2
from app.schemas import ProductSort, ProductStats, SalesTotals

logger = logging.getLogger("admin.grpc")


def from_proto_sort(value: int) -> ProductSort:
    if value == admin_pb2.PRODUCT_SORT_UNSPECIFIED:
        return ProductSort.MOST_SOLD
    return ProductSort(admin_pb2.ProductSort.Name(value))  # ValueError si la valeur est inconnue


def to_proto_stats(stats: ProductStats) -> admin_pb2.ProductStats:
    return admin_pb2.ProductStats(
        product_id=stats.product_id,
        name=stats.name,
        category=catalog_pb2.Category.Value(stats.category),
        image_url=stats.image_url,
        base_price_cents=stats.base_price_cents,
        sold_quantity=stats.sold_quantity,
        revenue_cents=stats.revenue_cents,
        cost_cents=stats.cost_cents,
        profit_cents=stats.profit_cents,
        margin_percent=stats.margin_percent,
    )


def to_proto_totals(totals: SalesTotals) -> admin_pb2.SalesTotals:
    return admin_pb2.SalesTotals(
        paid_orders=totals.paid_orders,
        sold_quantity=totals.sold_quantity,
        revenue_cents=totals.revenue_cents,
        cost_cents=totals.cost_cents,
        profit_cents=totals.profit_cents,
        margin_percent=totals.margin_percent,
    )


class AdminGrpcServicer(admin_pb2_grpc.AdminServiceServicer):
    def __init__(self, catalog: CatalogClient):
        self.catalog = catalog

    def ListProductStats(self, request, context):
        try:
            sort = from_proto_sort(request.sort)
        except ValueError:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, f"Tri inconnu : {request.sort}")

        try:
            products = self.catalog.list_products(request.category)
        except grpc.RpcError as error:
            if error.code() == grpc.StatusCode.INVALID_ARGUMENT:  # catégorie inconnue du Catalogue
                context.abort(grpc.StatusCode.INVALID_ARGUMENT, error.details())
            logger.exception("Catalog Service injoignable")
            context.abort(grpc.StatusCode.UNAVAILABLE, "Catalog Service indisponible, réessayez dans un instant.")

        try:
            with SessionLocal() as session:
                stats, totals = AdminService(session).product_stats(products, sort)
        except SQLAlchemyError:
            logger.exception("Erreur PostgreSQL")
            context.abort(grpc.StatusCode.UNAVAILABLE, "Base de données de l'administration indisponible.")

        logger.info(
            "ListProductStats(%s, %s) -> %d produits, %d vendus",
            catalog_pb2.Category.Name(request.category), sort.value, len(stats), totals.sold_quantity,
        )
        return admin_pb2.ListProductStatsResponse(
            products=[to_proto_stats(product) for product in stats], totals=to_proto_totals(totals)
        )


def create_grpc_server(port: int, catalog: CatalogClient) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    admin_pb2_grpc.add_AdminServiceServicer_to_server(AdminGrpcServicer(catalog), server)
    server.add_insecure_port(f"[::]:{port}")
    return server
