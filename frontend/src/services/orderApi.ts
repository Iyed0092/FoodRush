// Client gRPC-Web de l'Order Service (via Envoy, comme pour le Catalogue).
//
// On envoie uniquement les CHOIX du client (identifiants et quantités) :
// les prix sont lus dans le Catalogue et calculés par l'Order Service.

import { GrpcWebFetchTransport } from "@protobuf-ts/grpcweb-transport";
import { RpcError } from "@protobuf-ts/runtime-rpc";
import { OrderServiceClient } from "../generated/order.client";
import type { Order, OrderItemRequest } from "../types/order";
import { ENVOY_URL } from "./catalogApi";

const client = new OrderServiceClient(new GrpcWebFetchTransport({ baseUrl: ENVOY_URL }));

export async function createOrder(items: OrderItemRequest[]): Promise<Order> {
  const { response } = await client.createOrder({ items });
  if (!response.order) throw new Error("Réponse de l'Order Service incomplète.");
  return response.order;
}

export async function getOrder(orderId: string): Promise<Order> {
  const { response } = await client.getOrder({ orderId });
  if (!response.order) throw new Error("Réponse de l'Order Service incomplète.");
  return response.order;
}

// Message lisible pour l'utilisateur. Une commande refusée (INVALID_ARGUMENT)
// contient l'explication écrite par le serveur.
export function orderErrorMessage(error: unknown): string {
  if (error instanceof RpcError && error.code === "INVALID_ARGUMENT") return decodeGrpcMessage(error.message);
  if (error instanceof RpcError && error.code === "NOT_FOUND") return "Cette commande n'existe pas.";
  // UNAVAILABLE : l'Order Service, le Catalogue ou une base ne répond pas.
  return "Commande impossible pour le moment : un service FoodRush ne répond pas. Le backend (Docker) est-il démarré ?";
}

// Le protocole gRPC transporte le message d'erreur dans un en-tête HTTP, encodé
// en pourcentages ("é" devient "%C3%A9") : on le décode avant de l'afficher.
function decodeGrpcMessage(message: string): string {
  try {
    return decodeURIComponent(message);
  } catch {
    return message;
  }
}
