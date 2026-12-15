"""Validation de la carte et règles de refus (sans base de données ni réseau)."""

from datetime import datetime, timezone

import pytest
from conftest import ACCEPTED_NUMBER, REFUSED_NUMBER, make_card

from app.card import InvalidCardError, passes_luhn
from app.payment_service import PAYMENT_LIMIT_CENTS, simulate_payment
from app.schemas import PaymentStatus

NOW = datetime(2026, 12, 14, tzinfo=timezone.utc)


def test_valid_card_keeps_only_what_can_be_stored():
    card = make_card(holder="  Camille Martin ")
    assert (card.holder, card.brand, card.last4) == ("Camille Martin", "Visa", "4242")
    assert "4242424242424242" not in repr(card)
    assert "987" not in repr(card)


def test_brands():
    assert make_card(number="5555 5555 5555 4444").brand == "Mastercard"
    with pytest.raises(InvalidCardError, match="Visa et Mastercard"):
        make_card(number="3782 822463 10005")  # American Express


def test_luhn():
    assert passes_luhn("4242424242424242")
    assert not passes_luhn("4242424242424241")
    assert not passes_luhn("2442424242424242")  # deux chiffres inversés


@pytest.mark.parametrize("number", ["4242 4242 4242 4241", "", "4242", "4242 4242 4242 424a", "٤٢٤٢٤٢٤٢٤٢٤٢٤٢٤٢"])
def test_invalid_number_is_rejected_without_being_repeated(number):
    with pytest.raises(InvalidCardError) as error:
        make_card(number=number)
    assert str(error.value) == "Le numéro de carte est invalide."


def test_expiry_date():
    make_card(expiry_month=12, expiry_year=2026, now=NOW)  # valable jusqu'à la fin du mois
    for month, year in [(11, 2026), (12, 2025)]:
        with pytest.raises(InvalidCardError, match="expirée"):
            make_card(expiry_month=month, expiry_year=year, now=NOW)
    for month, year in [(0, 2030), (13, 2030), (12, 30), (1, 2090)]:
        with pytest.raises(InvalidCardError, match="date d'expiration est invalide"):
            make_card(expiry_month=month, expiry_year=year, now=NOW)


@pytest.mark.parametrize("cvv", ["", "12", "12345", "12a"])
def test_invalid_cvv_is_rejected(cvv):
    with pytest.raises(InvalidCardError, match="CVV"):
        make_card(cvv=cvv)


def test_cvv_can_have_four_digits():
    make_card(cvv="1234")


@pytest.mark.parametrize("holder", ["", "   ", "A" * 101, ACCEPTED_NUMBER, "Camille\x00"])
def test_invalid_holder_is_rejected(holder):
    with pytest.raises(InvalidCardError, match="titulaire"):
        make_card(holder=holder)


def test_accepted_card():
    assert simulate_payment(make_card(), PAYMENT_LIMIT_CENTS) == (PaymentStatus.SUCCEEDED, "")


def test_refused_cards_can_be_replaced_by_another():
    status, reason = simulate_payment(make_card(number=REFUSED_NUMBER), 850)
    assert (status, reason) == (PaymentStatus.PENDING, "Carte refusée par la banque.")
    status, reason = simulate_payment(make_card(number="4111 1111 1111 1111"), 850)
    assert status is PaymentStatus.PENDING
    assert "cartes de test" in reason


def test_amount_above_the_limit_is_refused_for_good():
    status, reason = simulate_payment(make_card(), PAYMENT_LIMIT_CENTS + 1)
    assert status is PaymentStatus.FAILED
    assert "plafond" in reason
