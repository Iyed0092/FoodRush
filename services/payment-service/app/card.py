"""
Carte bancaire saisie par le client : validation et cartes de test.

SÉCURITÉ : le numéro complet et le CVV n'existent qu'en mémoire, le temps de la requête.
  - le CVV est vérifié puis oublié : il n'est même pas conservé dans Card ;
  - le numéro est exclu du repr() de Card, pour ne jamais apparaître dans un log ;
  - aucun message d'erreur ne répète une valeur saisie.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

MAX_HOLDER_LENGTH = 100
MAX_YEARS_AHEAD = 20

# Cartes de test -> raison du refus (vide = acceptée).
TEST_CARDS = {
    "4242424242424242": "",
    "5555555555554444": "",
    "4000000000000002": "Carte refusée par la banque.",
}
UNKNOWN_CARD = "Carte non reconnue : en mode démo, seules les cartes de test sont acceptées."


class InvalidCardError(Exception):
    """Saisie invalide. Le message (en français) explique quoi corriger, sans citer la saisie."""


@dataclass(frozen=True)
class Card:
    holder: str
    brand: str
    last4: str
    expiry_month: int
    expiry_year: int
    number: str = field(repr=False)

    def refusal_reason(self) -> str:
        """Réponse simulée de la banque : vide si la carte est acceptée."""
        return TEST_CARDS.get(self.number, UNKNOWN_CARD)


def passes_luhn(number: str) -> bool:
    """Algorithme de Luhn : en partant de la droite, un chiffre sur deux est doublé
    (moins 9 s'il dépasse 9) ; la somme doit être un multiple de 10."""
    total = 0
    for position, digit in enumerate(reversed(number)):
        value = int(digit)
        if position % 2 == 1:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total % 10 == 0


def card_brand(number: str) -> str:
    if number.startswith("4"):
        return "Visa"
    if 51 <= int(number[:2]) <= 55 or 2221 <= int(number[:4]) <= 2720:
        return "Mastercard"
    raise InvalidCardError("Seules les cartes Visa et Mastercard sont acceptées.")


def validate_card(
    holder: str, number: str, expiry_month: int, expiry_year: int, cvv: str, now: datetime | None = None
) -> Card:
    now = now or datetime.now(timezone.utc)

    holder = holder.strip()
    if not holder:
        raise InvalidCardError("Le nom du titulaire est obligatoire.")
    # Le nom est enregistré : un chiffre pourrait être un numéro de carte saisi dans le mauvais champ.
    if len(holder) > MAX_HOLDER_LENGTH or not holder.isprintable() or any(char.isdigit() for char in holder):
        raise InvalidCardError("Le nom du titulaire est invalide.")

    number = number.replace(" ", "")
    if not re.fullmatch(r"[0-9]{13,19}", number) or not passes_luhn(number):
        raise InvalidCardError("Le numéro de carte est invalide.")
    brand = card_brand(number)

    if not 1 <= expiry_month <= 12 or not 2000 <= expiry_year <= now.year + MAX_YEARS_AHEAD:
        raise InvalidCardError("La date d'expiration est invalide.")
    if (expiry_year, expiry_month) < (now.year, now.month):  # valable jusqu'à la fin du mois indiqué
        raise InvalidCardError("La carte est expirée.")

    if not re.fullmatch(r"[0-9]{3,4}", cvv):
        raise InvalidCardError("Le CVV doit contenir 3 ou 4 chiffres.")

    return Card(
        holder=holder,
        brand=brand,
        last4=number[-4:],
        expiry_month=expiry_month,
        expiry_year=expiry_year,
        number=number,
    )
