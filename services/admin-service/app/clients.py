"""
Clients gRPC de l'Admin Service vers les autres microservices.

L'Admin Service ne lit JAMAIS leurs bases : il leur pose la question en gRPC
natif, directement sur le réseau Docker / Kubernetes (Envoy n'intervient pas ici).
  - Catalog Service : la carte (noms, catégories, images, prix) ;
  - Order Service   : le contenu d'une commande payée, avec ses prix figés.
Toute erreur autre que NOT_FOUND (service arrêté...) est propagée en grpc.RpcError.
"""

import os

import grpc

from app.generated import catalog_pb2, catalog_pb2_grpc, order_pb2, order_pb2_grpc

TIMEOUT_SECONDS = 3


class CatalogClient:
    def __init__(self, address: str = os.getenv("CATALOG_GRPC_ADDRESS", "localhost:50051")):
        # Un "channel" gRPC est réutilisable et sûr entre plusieurs threads : on en garde un seul.
        self.stub = catalog_pb2_grpc.CatalogServiceStub(grpc.insecure_channel(address))

    def list_products(self, category: int = catalog_pb2.CATEGORY_UNSPECIFIED) -> list[catalog_pb2.Product]:
        """Les produits d'une catégorie, ou de toute la carte (CATEGORY_UNSPECIFIED)."""
        if category == catalog_pb2.CATEGORY_UNSPECIFIED:
            categories = self.stub.ListCategories(catalog_pb2.ListCategoriesRequest(), timeout=TIMEOUT_SECONDS).categories
        else:
            categories = [category]
        products = []
        for each in categories:
            request = catalog_pb2.ListProductsByCategoryRequest(category=each)
            products += self.stub.ListProductsByCategory(request, timeout=TIMEOUT_SECONDS).products
        return products

    def get_product(self, product_id: str) -> catalog_pb2.GetProductResponse | None:
        try:
            return self.stub.GetProduct(catalog_pb2.GetProductRequest(product_id=product_id), timeout=TIMEOUT_SECONDS)
        except grpc.RpcError as error:
            if error.code() == grpc.StatusCode.NOT_FOUND:
                return None
            raise


class OrderClient:
    def __init__(self, address: str = os.getenv("ORDER_GRPC_ADDRESS", "localhost:50052")):
        self.stub = order_pb2_grpc.OrderServiceStub(grpc.insecure_channel(address))

    def get_order(self, order_id: str) -> order_pb2.Order | None:
        """La commande avec ses lignes et ses prix figés, ou None si elle n'existe pas."""
        try:
            request = order_pb2.GetOrderRequest(order_id=order_id)
            return self.stub.GetOrder(request, timeout=TIMEOUT_SECONDS).order
        except grpc.RpcError as error:
            if error.code() == grpc.StatusCode.NOT_FOUND:
                return None
            raise
