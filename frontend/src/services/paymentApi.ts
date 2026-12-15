// Client gRPC-Web du Payment Service (via Envoy, comme pour les autres services).
//
// Le paiement est créé par l'événement "order.created" que l'Order Service publie sur
// Redis : il peut donc exister un court instant APRÈS la commande (erreur NOT_FOUND).
// Le montant n'est jamais envoyé : le Payment Service utilise celui de la commande.

import { GrpcWebFetchTransport } from "@protobuf-ts/grpcweb-transport";
import { RpcError } from "@protobuf-ts/runtime-rpc";
import { parseExpiry, type CardForm } from "../cardValidation";
import { PaymentServiceClient } from "../generated/payment.client";
import type { Payment } from "../types/payment";
import { ENVOY_URL } from "./catalogApi";
import { decodeGrpcMessage } from "./grpcMessage";

const client = new PaymentServiceClient(new GrpcWebFetchTransport({ baseUrl: ENVOY_URL }));

export async function getPaymentByOrder(orderId: string): Promise<Payment> {
  const { response } = await client.getPaymentByOrder({ orderId });
  if (!response.payment) throw new Error("Réponse du Payment Service incomplète.");
  return response.payment;
}

// Une carte refusée n'est pas une erreur : lire status et failureReason dans la réponse.
export async function submitPayment(orderId: string, card: CardForm): Promise<Payment> {
  const { month, year } = parseExpiry(card.expiry);
  const { response } = await client.submitPayment({
    orderId,
    cardHolder: card.holder,
    cardNumber: card.number,
    expiryMonth: month,
    expiryYear: year,
    cvv: card.cvv,
  });
  if (!response.payment) throw new Error("Réponse du Payment Service incomplète.");
  return response.payment;
}

export function isInvalidCardError(error: unknown): boolean {
  return error instanceof RpcError && error.code === "INVALID_ARGUMENT";
}

export function paymentErrorMessage(error: unknown): string {
  if (error instanceof RpcError && ["INVALID_ARGUMENT", "FAILED_PRECONDITION"].includes(error.code)) {
    return decodeGrpcMessage(error.message);
  }
  return "Le service de paiement ne répond pas. Réessayez dans quelques instants.";
}
