"""
Client gRPC du Catalog Service.

L'Order Service ne lit JAMAIS la base du Catalogue : il lui pose la question
en gRPC natif, directement sur le réseau Docker (catalog-service:50051).
Envoy n'intervient pas ici : il ne sert qu'à traduire le gRPC-Web du navigateur.
"""

import os

import grpc

from app.generated import catalog_pb2, catalog_pb2_grpc


class CatalogClient:
    def __init__(self, address: str = os.getenv("CATALOG_GRPC_ADDRESS", "localhost:50051")):
        # Un "channel" gRPC est réutilisable et sûr entre plusieurs threads : on en garde un seul.
        self.stub = catalog_pb2_grpc.CatalogServiceStub(grpc.insecure_channel(address))

    def get_product(self, product_id: str) -> catalog_pb2.GetProductResponse | None:
        """Le produit, sa recette et ses options avec leurs prix ACTUELS, ou None s'il n'existe pas.
        Toute autre erreur (Catalogue arrêté...) est propagée sous forme de grpc.RpcError."""
        try:
            return self.stub.GetProduct(catalog_pb2.GetProductRequest(product_id=product_id), timeout=3)
        except grpc.RpcError as error:
            if error.code() == grpc.StatusCode.NOT_FOUND:
                return None
            raise
