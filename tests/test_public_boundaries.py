from dataclasses import replace
from unittest.mock import Mock

import pytest
from twilio.request_validator import RequestValidator

from app import create_app
from config import settings
from models.db import DatabaseError
from services.bot_service import ReceiptOwnerMismatch


PUBLIC = replace(
    settings, environment="tunnel", enable_demo_api=False,
    twilio_validate_requests=True, flask_debug=False,
    twilio_auth_token="test-token", twilio_webhook_url="https://bot.example/webhook",
)
DEMO = replace(PUBLIC, environment="development", enable_demo_api=True)
FORM = {"From": "whatsapp:+15550100001", "MessageSid": "SM" + "1" * 32, "Body": "help"}


@pytest.mark.parametrize("override", [
    {"enable_demo_api": True}, {"flask_debug": True},
    {"twilio_validate_requests": False}, {"twilio_auth_token": ""},
    {"twilio_webhook_url": "https://bot.example/webhook?mode=test"},
])
def test_unsafe_public_settings_are_rejected(override):
    with pytest.raises(ValueError):
        create_app(replace(PUBLIC, **override))


@pytest.mark.parametrize("environment", ["production", "tunnel"])
def test_public_app_has_no_demo_rules(environment):
    app = create_app(replace(PUBLIC, environment=environment))
    assert all(not rule.rule.startswith("/api/") for rule in app.url_map.iter_rules())
    assert app.test_client().get("/health").status_code == 200


def test_demo_is_local_and_has_no_webhook():
    client = create_app(DEMO).test_client()
    assert client.post("/api/nlp", json={"text": "help"}).status_code == 200
    assert client.post("/api/nlp", base_url="https://demo.example").status_code == 404
    assert client.post("/api/nlp", environ_overrides={"REMOTE_ADDR": "192.0.2.1"}).status_code == 404
    assert client.post("/webhook").status_code == 404


def signed_post(client, form):
    signature = RequestValidator(PUBLIC.twilio_auth_token).compute_signature(
        PUBLIC.twilio_webhook_url, form
    )
    return client.post("/webhook", data=form, headers={"X-Twilio-Signature": signature})


def test_webhook_authentication_and_input_validation_precede_database_and_media():
    app = create_app(PUBLIC)
    bot = Mock()
    speech = Mock()
    app.extensions.update(bot=bot, speech=speech)
    client = app.test_client()
    assert client.post("/webhook", data=FORM).status_code == 403
    assert client.post("/webhook", data=FORM, headers={"X-Twilio-Signature": "invalid"}).status_code == 403
    assert signed_post(client, dict(FORM, MessageSid="")).status_code == 400
    assert signed_post(client, dict(FORM, From="+15550100001")).status_code == 400
    assert not bot.mock_calls
    assert not speech.mock_calls


def test_valid_signature_uses_public_url_and_replays_before_media():
    app = create_app(PUBLIC)
    bot = Mock()
    bot.get_processed_response.return_value = "recorded response"
    speech = Mock()
    app.extensions.update(bot=bot, speech=speech)
    client = app.test_client()
    form = dict(FORM, NumMedia="1", MediaUrl0="https://example.test", MediaContentType0="audio/ogg")
    reply = signed_post(client, form)
    assert reply.status_code == 200
    assert b"recorded response" in reply.data
    bot.handle_text.assert_not_called()
    assert not speech.mock_calls


@pytest.mark.parametrize("error, status", [(ReceiptOwnerMismatch(), 400), (DatabaseError(), 503)])
def test_receipt_failure_never_dispatches(error, status):
    app = create_app(PUBLIC)
    bot = Mock()
    bot.get_processed_response.side_effect = error
    app.extensions["bot"] = bot
    assert signed_post(app.test_client(), FORM).status_code == status
    bot.handle_text.assert_not_called()


@pytest.mark.parametrize("quantity", [True, 1.75, 0, -1, 1_000_001, "1.0", None, []])
def test_invalid_quantities_do_not_reach_trading(quantity):
    app = create_app(DEMO)
    trading = Mock()
    app.extensions["trading"] = trading
    client = app.test_client()
    payload = {"phone": "+15550100001", "symbol": "ECO", "order_type": "BUY", "quantity": quantity}
    assert client.post("/api/orders", json=payload).status_code == 400
    assert client.post("/api/orders", json=[payload]).status_code == 400
    trading.place_order.assert_not_called()


@pytest.mark.parametrize("quantity, expected", [(1, 1), ("1000000", 1_000_000)])
def test_valid_order_quantity_is_preserved(quantity, expected):
    app = create_app(DEMO)
    trading = Mock()
    trading.place_order.return_value = {"ok": True}
    app.extensions["trading"] = trading
    payload = {"phone": "+15550100001", "symbol": "ECO", "order_type": "BUY", "quantity": quantity}
    assert app.test_client().post("/api/orders", json=payload).status_code == 200
    trading.place_order.assert_called_once_with(
        phone=payload["phone"], symbol="ECO", order_type="BUY", quantity=expected
    )
