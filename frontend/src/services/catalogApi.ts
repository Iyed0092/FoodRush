// Client gRPC-Web du Catalog Service.
//
// Le navigateur ne parle pas gRPC natif : on envoie du gRPC-Web à Envoy (port 8080),
// qui le traduit en gRPC pour le serveur Python. Aucune requête REST ici.

import { GrpcWebFetchTransport } from "@protobuf-ts/grpcweb-transport";
import { CatalogServiceClient } from "../generated/catalog.client";
import type { Category, Product, ProductDetails } from "../types/product";

export const ENVOY_URL = import.meta.env.VITE_ENVOY_URL ?? "http://localhost:8080";

// Le "client" est généré depuis catalog.proto : il a une méthode par rpc du service.
const client = new CatalogServiceClient(new GrpcWebFetchTransport({ baseUrl: ENVOY_URL }));

export async function listCategories(): Promise<Category[]> {
  const { response } = await client.listCategories({});
  return response.categories;
}

export async function listProductsByCategory(category: Category): Promise<Product[]> {
  const { response } = await client.listProductsByCategory({ category });
  return response.products;
}

// Le produit, sa recette et ses options. Erreur gRPC NOT_FOUND si l'identifiant est inconnu.
export async function getProduct(productId: string): Promise<ProductDetails> {
  const { response } = await client.getProduct({ productId });
  if (!response.product) throw new Error("Réponse du Catalogue incomplète.");
  return { ...response, product: response.product };
}
