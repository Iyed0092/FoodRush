"""
Serveur gRPC du Payment Service.

Rôle de ce fichier : traduire les messages Protocol Buffers (payment.proto),
appeler PaymentService, et traduire les erreurs en codes gRPC.

SÉCURITÉ : ne jamais journaliser `request` dans SubmitPayment (numéro de carte et CVV).
"""

import logging
import os
import time
from concurrent import futures

import grpc
from sqlalchemy.exc import SQLAlchemyError

from app.card import InvalidCardError, validate_card
from app.database import SessionLocal
from app.generated import payment_pb2, payment_pb2_grpc
from app.payment_service import PaymentNotFoundError, PaymentNotPendingError, PaymentService
from app.schemas import Payment

logger = logging.getLogger("payment.grpc")

# Durée simulée de la réponse de la banque, pour voir « traitement en cours » à l'écran.
PAYMENT_DELAY_SECONDS = float(os.getenv("PAYMENT_DELAY_SECONDS", "0"))


def to_proto_payment(payment: Payment) -> payment_pb2.Payment:
    return payment_pb2.Payment(
        id=payment.id,
        order_id=payment.order_id,
        amount_cents=payment.amount_cents,
        status=payment_pb2.PaymentStatus.Value(payment.status.value),
        failure_reason=payment.failure_reason,
        created_at=payment.created_at.isoformat(),
        card_brand=payment.card_brand,
        card_last4=payment.card_last4,
    )


class PaymentGrpcServicer(payment_pb2_grpc.PaymentServiceServicer):
    def GetPaymentByOrder(self, request, context):
        try:
            with SessionLocal() as session:
                payment = PaymentService(session).get_payment_by_order(request.order_id)
        except SQLAlchemyError:
            logger.exception("Erreur PostgreSQL")
            context.abort(grpc.StatusCode.UNAVAILABLE, "Base de données des paiements indisponible.")

        if payment is None:
            context.abort(grpc.StatusCode.NOT_FOUND, f"Aucun paiement pour la commande : {request.order_id}")

        logger.info("GetPaymentByOrder(%s) -> %s", payment.order_id, payment.status.value)
        return payment_pb2.GetPaymentByOrderResponse(payment=to_proto_payment(payment))

    def SubmitPayment(self, request, context):
        try:
            card = validate_card(
                request.card_holder, request.card_number, request.expiry_month, request.expiry_year, request.cvv
            )
        except InvalidCardError as error:
            logger.info("SubmitPayment(%s) -> saisie invalide", request.order_id)
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(error))

        time.sleep(PAYMENT_DELAY_SECONDS)  # avant la transaction, pour ne pas garder le verrou
        try:
            with SessionLocal() as session:
                payment = PaymentService(session).submit_payment(request.order_id, card)
        except PaymentNotFoundError as error:
            context.abort(grpc.StatusCode.NOT_FOUND, str(error))
        except PaymentNotPendingError as error:
            context.abort(grpc.StatusCode.FAILED_PRECONDITION, str(error))
        except SQLAlchemyError:
            logger.exception("Erreur PostgreSQL")
            context.abort(grpc.StatusCode.UNAVAILABLE, "Base de données des paiements indisponible.")

        logger.info("SubmitPayment(%s) -> %s %s", payment.order_id, payment.status.value, payment.failure_reason)
        return payment_pb2.SubmitPaymentResponse(payment=to_proto_payment(payment))


def create_grpc_server(port: int) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    payment_pb2_grpc.add_PaymentServiceServicer_to_server(PaymentGrpcServicer(), server)
    server.add_insecure_port(f"[::]:{port}")
    return server
