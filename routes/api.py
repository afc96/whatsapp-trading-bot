import re

from flask import Blueprint, abort, current_app, jsonify, request

api_bp = Blueprint("api", __name__)


@api_bp.before_request
def require_local_demo_request():
    if request.remote_addr not in {"127.0.0.1", "::1"}:
        abort(404)
    if not re.fullmatch(r"(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]+)?", request.host):
        abort(404)


def _json_error(message: str, status: int = 400):
    return jsonify({"ok": False, "error": message}), status


def _positive_int(value, default: int, maximum: int) -> int:
    try:
        parsed = int(value or default)
    except (TypeError, ValueError):
        parsed = default
    return min(max(parsed, 1), maximum)


def _parse_positive_int(value, maximum: int) -> int | None:
    if type(value) is not int and not (
        isinstance(value, str) and re.fullmatch(r"[0-9]+", value)
    ):
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if 1 <= parsed <= maximum else None


@api_bp.route("/nlp", methods=["POST"])
def parse_nlp():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("text", ""), str):
        return _json_error("request body must contain string text")
    text = payload.get("text", "")
    parsed = current_app.extensions["nlp"].parse(text)
    return jsonify({"ok": True, "parsed": parsed.to_dict()})


@api_bp.route("/message", methods=["POST"])
def simulate_message():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _json_error("request body must be a JSON object")
    text = payload.get("text", "")
    phone = payload.get("phone", "+263771000001")
    if not isinstance(text, str) or not text.strip():
        return _json_error("text is required")
    if not isinstance(phone, str):
        return _json_error("phone must be a string")
    phone = current_app.extensions["trading"].normalize_phone(phone)
    if not phone or len(phone) > 30:
        return _json_error("invalid phone")
    reply = current_app.extensions["bot"].handle_text(phone, text)
    return jsonify({"ok": True, "reply": reply})


@api_bp.route("/prices", methods=["GET"])
def prices():
    rows = current_app.extensions["trading"].list_prices()
    return jsonify({"ok": True, "data": rows})


@api_bp.route("/prices/<symbol>", methods=["GET"])
def price(symbol):
    row = current_app.extensions["trading"].get_price(symbol)
    if not row:
        return _json_error("instrument not found", 404)
    return jsonify({"ok": True, "data": row})


@api_bp.route("/portfolio/<path:phone>", methods=["GET"])
def portfolio(phone):
    rows = current_app.extensions["trading"].get_portfolio(phone)
    return jsonify({"ok": True, "data": rows})


@api_bp.route("/balance/<path:phone>", methods=["GET"])
def balance(phone):
    row = current_app.extensions["trading"].get_balance(phone)
    if not row:
        return _json_error("balance not found", 404)
    return jsonify({"ok": True, "data": row})


@api_bp.route("/orders/<path:phone>", methods=["GET"])
def orders(phone):
    limit = _positive_int(request.args.get("limit"), default=10, maximum=50)
    date_range = request.args.get("date_range")
    rows = current_app.extensions["trading"].get_order_history(
        phone, limit, date_range
    )
    return jsonify({"ok": True, "data": rows})


@api_bp.route("/orders", methods=["POST"])
def place_order():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _json_error("request body must be a JSON object")
    required = ["phone", "symbol", "order_type", "quantity"]
    missing = [field for field in required if field not in payload]
    if missing:
        return _json_error(f"missing fields: {', '.join(missing)}")
    for field, maximum in (("phone", 30), ("symbol", 120), ("order_type", 4)):
        value = payload[field]
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= maximum:
            return _json_error(f"invalid {field}")
        payload[field] = value.strip()
    if payload["order_type"].upper() not in {"BUY", "SELL"}:
        return _json_error("order_type must be BUY or SELL")
    quantity = _parse_positive_int(payload.get("quantity"), maximum=1_000_000)
    if quantity is None:
        return _json_error("quantity must be a positive integer")
    result = current_app.extensions["trading"].place_order(
        phone=payload["phone"],
        symbol=payload["symbol"],
        order_type=payload["order_type"],
        quantity=quantity,
    )
    return jsonify(result), 200 if result.get("ok") else 400
