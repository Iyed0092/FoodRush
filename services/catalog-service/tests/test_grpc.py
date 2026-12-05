"""Tests de bout en bout : un vrai client gRPC appelle le serveur gRPC en cours d'exécution."""

import os

import grpc
import pytest

from app.generated import catalog_pb2, catalog_pb2_grpc


@pytest.fixture
def stub():
    address = os.getenv("CATALOG_GRPC_ADDRESS", "localhost:50051")
    with grpc.insecure_channel(address) as channel:
        yield catalog_pb2_grpc.CatalogServiceStub(channel)


def test_list_categories(stub):
    response = stub.ListCategories(catalog_pb2.ListCategoriesRequest(), timeout=5)
    names = [catalog_pb2.Category.Name(category) for category in response.categories]
    assert names == ["BURGER", "PIZZA", "WRAP", "FRENCH_TACOS", "SANDWICH", "FRIED_CHICKEN", "SALAD", "BOWL", "DESSERT"]


def test_list_pizzas_returns_only_pizzas(stub):
    request = catalog_pb2.ListProductsByCategoryRequest(category=catalog_pb2.PIZZA)
    response = stub.ListProductsByCategory(request, timeout=5)

    assert "Pizza Margherita" in [product.name for product in response.products]
    assert all(product.category == catalog_pb2.PIZZA for product in response.products)


def test_missing_category_returns_invalid_argument(stub):
    with pytest.raises(grpc.RpcError) as error:
        stub.ListProductsByCategory(catalog_pb2.ListProductsByCategoryRequest(), timeout=5)
    assert error.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_get_product_returns_recipe_and_options(stub):
    response = stub.GetProduct(catalog_pb2.GetProductRequest(product_id="tacos-chicken"), timeout=5)

    assert response.product.category == catalog_pb2.FRENCH_TACOS
    assert "cheese-sauce" in [sauce.id for sauce in response.sauces]
    cordon_bleu = next(extra for extra in response.extras if extra.id == "cordon-bleu")
    assert (cordon_bleu.unit, cordon_bleu.price_cents) == ("piece", 250)
    assert len(response.beverages) > 0


def test_unknown_product_returns_not_found(stub):
    with pytest.raises(grpc.RpcError) as error:
        stub.GetProduct(catalog_pb2.GetProductRequest(product_id="sushi"), timeout=5)
    assert error.value.code() == grpc.StatusCode.NOT_FOUND
