"""Schémas Pydantic du Payment Service : l'événement reçu et le paiement renvoyé.

La carte saisie n'est volontairement PAS un schéma Pydantic : ses messages d'erreur
répètent la valeur reçue, donc le numéro de carte (voir card.py)."""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class PaymentStatus(str, Enum):
    PENDING = "PENDING"  # à payer
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"  # refus définitif


class OrderCreatedEvent(BaseModel):
    """Événement publié par l'Order Service. Redis transporte du texte : Pydantic convertit."""

    event_id: str
    event_type: Literal["order.created"]
    order_id: str = Field(min_length=1, max_length=36)
    amount_cents: int = Field(ge=0, le=2_147_483_647)  # limite du type INTEGER
    occurred_at: datetime


class Payment(BaseModel):
    id: str
    order_id: str
    amount_cents: int
    status: PaymentStatus
    failure_reason: str
    created_at: datetime
    card_brand: str = ""  # dernière carte utilisée
    card_last4: str = ""
