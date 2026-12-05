"""
Petit client gRPC en ligne de commande, pour vérifier le serveur sans React ni Envoy.

Utilisation (dans le conteneur) :
    docker compose exec catalog-service python -m app.grpc_client PIZZA            # une catégorie
    docker compose exec catalog-service python -m app.grpc_client chicken-burger   # un produit et ses options
"""

import os
import sys

import grpc

from app.generated import catalog_pb2, catalog_pb2_grpc

address = os.getenv("CATALOG_GRPC_ADDRESS", "localhost:50051")
argument = sys.argv[1] if len(sys.argv) > 1 else "BURGER"


def euros(cents: int) -> str:
    return f"{cents / 100:.2f} €"


with grpc.insecure_channel(address) as channel:
    stub = catalog_pb2_grpc.CatalogServiceStub(channel)  # le "stub" = l'objet client généré

    categories = stub.ListCategories(catalog_pb2.ListCategoriesRequest())
    category_names = [catalog_pb2.Category.Name(c) for c in categories.categories]
    print("Catégories :", category_names)

    if argument.upper() in category_names:
        request = catalog_pb2.ListProductsByCategoryRequest(category=catalog_pb2.Category.Value(argument.upper()))
        response = stub.ListProductsByCategory(request)
        print(f"Produits {argument.upper()} :")
        for product in response.products:
            print(f"  - {product.id:<24} {product.name:<34} {euros(product.base_price_cents)}")
    else:
        details = stub.GetProduct(catalog_pb2.GetProductRequest(product_id=argument))
        print(f"{details.product.name} : {euros(details.product.base_price_cents)}")
        for item in details.product.ingredients:
            print(f"  ingrédient {item.name:<28} {item.quantity} {item.unit:<6} {'retirable' if item.removable else ''}")
        for label, options in [("sauce", details.sauces), ("extra", details.extras), ("boisson", details.beverages)]:
            for option in options:
                print(f"  {label:<10} {option.name:<28} {option.quantity} {option.unit:<6} {euros(option.price_cents)} (max {option.max_quantity})")
