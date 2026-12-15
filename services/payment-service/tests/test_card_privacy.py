"""Le numéro de carte et le CVV ne doivent rester NULLE PART : base, Redis, logs, réponses."""

import logging
import socket

import grpc
import pytest
from conftest import ACCEPTED_NUMBER, REFUSED_NUMBER, card_fields
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError
from test_payments_db import create

from app.database import SessionLocal, engine
from app.events import publish_pending_events
from app.generated import payment_pb2, payment_pb2_grpc
from app.grpc_server import create_grpc_server

BAD_LUHN = "4242 4242 4242 4241"
CVV = "9173"  # valeur cherchée ensuite dans les logs et les réponses


@pytest.fixture
def local_stub():
    """Serveur gRPC lancé DANS le test, pour capturer ses logs."""
    with socket.socket() as free:
        free.bind(("localhost", 0))
        port = free.getsockname()[1]
    server = create_grpc_server(port)
    server.start()
    with grpc.insecure_channel(f"localhost:{port}") as channel:
        yield payment_pb2_grpc.PaymentServiceStub(channel)
    server.stop(grace=0)


def submit(stub, order_id, number):
    fields = card_fields(number=number, cvv=CVV)
    request = payment_pb2.SubmitPaymentRequest(
        order_id=order_id, card_holder=fields["holder"], card_number=fields["number"],
        expiry_month=fields["expiry_month"], expiry_year=fields["expiry_year"], cvv=fields["cvv"],
    )
    try:
        return str(stub.SubmitPayment(request, timeout=10))
    except grpc.RpcError as error:
        return f"{error.code()} {error.details()}"


def assert_no_card_number(content: str):
    compact = content.replace(" ", "")
    for number in (ACCEPTED_NUMBER, REFUSED_NUMBER, BAD_LUHN):
        assert number.replace(" ", "") not in compact


def database_content() -> str:
    with engine.connect() as connection:
        return "\n".join(
            str(row)
            for table in inspect(engine).get_table_names()
            for row in connection.execute(text(f'SELECT * FROM "{table}"'))
        )


def redis_content(client) -> str:
    return "\n".join(str(client.xrange(key)) for key in client.scan_iter(_type="stream"))


def test_card_data_is_never_kept(local_stub, redis_client, order_id, make_stream, caplog):
    caplog.set_level(logging.DEBUG)
    create(order_id)
    answers = [submit(local_stub, order_id, number) for number in (BAD_LUHN, REFUSED_NUMBER, ACCEPTED_NUMBER, ACCEPTED_NUMBER)]
    assert "INVALID_ARGUMENT" in answers[0]
    assert "refus" in answers[1]
    assert "SUCCEEDED" in answers[2]
    assert "FAILED_PRECONDITION" in answers[3]
    publish_pending_events(redis_client, make_stream())

    stored = database_content()
    assert "Camille Martin" in stored  # la recherche porte bien sur les bonnes données
    assert order_id in caplog.text
    for content in (stored, redis_content(redis_client), caplog.text, "\n".join(answers)):
        assert_no_card_number(content)
    assert CVV not in caplog.text
    assert "Camille Martin" not in redis_content(redis_client)


def test_no_column_can_hold_a_card_number_or_cvv():
    columns = {column["name"]: column["type"] for column in inspect(engine).get_columns("payment_attempts")}
    assert set(columns) == {
        "id", "payment_id", "card_brand", "card_last4", "card_holder",
        "expiry_month", "expiry_year", "failure_reason", "created_at",
    }
    assert columns["card_last4"].length == 4


def test_database_errors_do_not_show_the_values():
    with SessionLocal() as session, pytest.raises(SQLAlchemyError) as error:
        session.execute(text("SELECT * FROM missing_table WHERE holder = :holder"), {"holder": "Camille Martin"})
    assert "Camille Martin" not in str(error.value)
