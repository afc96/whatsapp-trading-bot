import re
from typing import Dict, Optional

from services.nlp_service import (
    ACCOUNT_BALANCE,
    BUY_STOCK,
    CANCEL,
    CONFIRM,
    HELP,
    MARKET_PRICES,
    SELL_STOCK,
    STOCK_PRICE,
    TRANSACTION_HISTORY,
    UNKNOWN,
    VIEW_PORTFOLIO,
    ParsedCommand,
    normalize_text,
)

from services.session_service import SqlSession
from services.trading_service import TradingService


class ReceiptOwnerMismatch(Exception):
    pass


class BotService:
    def __init__(self, settings, nlp, trading, responses):
        self.settings = settings
        self.nlp = nlp
        self.trading = trading
        self.responses = responses

    @staticmethod
    def _receipt(cursor, phone, message_sid, *, lock=False):
        # A serializable update lock also claims the key when there is no row yet.
        hint = "WITH (UPDLOCK, HOLDLOCK)" if lock else ""
        row = cursor.execute(
            f"SELECT phone_number, response_text FROM dbo.ProcessedMessages {hint} WHERE message_sid = ?",
            message_sid,
        ).fetchone()
        if row is None:
            return None
        if row[0] != phone:
            raise ReceiptOwnerMismatch()
        return row[1]

    def get_processed_response(self, phone, message_sid):
        with self.trading.db.connection() as conn:
            return self._receipt(conn.cursor(), phone, message_sid)

    def handle_text(
        self, phone: str, text: str, message_sid: Optional[str] = None,
        source: str = "text", *, fallback_reply: Optional[str] = None,
    ) -> str:
        # Providers can be slow. Resolve input before taking database locks.
        parsed = self.nlp.parse(text) if fallback_reply is None else None
        with self.trading.db.connection() as conn:
            cursor = conn.cursor()
            if message_sid is not None:
                receipt = self._receipt(cursor, phone, message_sid, lock=True)
                if receipt is not None:
                    return receipt

            if parsed is None:
                response = fallback_reply
            else:
                trading = TradingService(self.trading.db, self.settings, cursor=cursor)
                session = SqlSession(cursor, phone, self.settings.session_ttl_seconds)
                conversation = Conversation(self.settings, self.nlp, trading, self.responses, session)
                response = conversation.route(phone, text, parsed)
                if source == "voice":
                    response = f'I heard: "{text}"\n\n{response}'

            if message_sid is not None:
                cursor.execute(
                    """
                    INSERT INTO dbo.ProcessedMessages (message_sid, phone_number, response_text)
                    VALUES (?, ?, ?)
                    """,
                    message_sid, phone, response,
                )
            conn.commit()

        if parsed is not None:
            self.trading.audit(phone, text, parsed.to_dict(), response)
        return response


class Conversation:
    def __init__(self, settings, nlp, trading, responses, session):
        self.settings = settings
        self.nlp = nlp
        self.trading = trading
        self.responses = responses
        self.session = session

    def route(self, phone: str, text: str, parsed: ParsedCommand) -> str:
        pending = self.session.load()

        if parsed.intent == HELP:
            return self.responses.help()

        if parsed.intent == CANCEL:
            self.session.clear()
            return "Cancelled. No order has been placed."

        if parsed.intent == CONFIRM:
            return self._handle_confirmation(phone, pending)

        if pending:
            if pending.get("awaiting_confirmation"):
                return "Please reply YES to confirm this order or NO to cancel it."
            return self._continue_pending(phone, text, pending, parsed)

        if parsed.intent == UNKNOWN:
            return self.responses.unknown()

        return self._handle_parsed(phone, parsed)

    def _continue_pending(
        self, phone: str, text: str, pending: Dict, parsed: ParsedCommand
    ) -> str:
        if parsed.symbol and not pending.get("symbol"):
            pending["symbol"] = parsed.symbol
        if parsed.quantity and not pending.get("quantity"):
            pending["quantity"] = parsed.quantity

        if not pending.get("quantity"):
            pending["quantity"] = self._quantity_from_short_reply(text)
        if not pending.get("symbol"):
            short_symbol = self.nlp.resolve_symbol(parsed.normalized_text)
            if short_symbol:
                pending["symbol"] = short_symbol

        missing = []
        if pending["intent"] in {BUY_STOCK, SELL_STOCK}:
            if not pending.get("symbol"):
                missing.append("symbol")
            if not pending.get("quantity"):
                missing.append("quantity")
        elif pending["intent"] == STOCK_PRICE and not pending.get("symbol"):
            missing.append("symbol")
        pending["missing_fields"] = missing

        if missing:
            self.session.save(pending)
            return self.responses.ask_missing(pending)

        self.session.clear()
        completed = ParsedCommand(
            intent=pending["intent"],
            symbol=pending.get("symbol"),
            quantity=pending.get("quantity"),
            limit=pending.get("limit"),
            date_range=pending.get("date_range"),
            confidence=parsed.confidence,
            raw_text=text,
            normalized_text=parsed.normalized_text,
            source="clarification",
        )
        return self._handle_parsed(phone, completed)

    def _quantity_from_short_reply(self, text: str) -> Optional[int]:
        normalized = (text or "").strip().lower()
        if re.fullmatch(r"\d+", normalized):
            return int(normalized)
        return self.nlp.extract_quantity(normalize_text(f"buy {normalized} shares"))

    def _handle_confirmation(self, phone: str, pending: Optional[Dict]) -> str:
        if not pending:
            return "There is nothing waiting for confirmation. Type HELP to see what I can do."
        if not pending.get("awaiting_confirmation"):
            return self.responses.ask_missing(pending)
        self.session.clear()
        result = self.trading.place_order(
            phone=phone,
            symbol=pending["symbol"],
            order_type=pending["order_type"],
            quantity=pending["quantity"],
        )
        return self.responses.order_result(result)

    def _handle_parsed(self, phone: str, parsed: ParsedCommand) -> str:
        if parsed.missing_fields:
            pending = parsed.to_dict()
            self.session.save(pending)
            return self.responses.ask_missing(pending)

        if parsed.intent == BUY_STOCK:
            return self._handle_trade(phone, parsed, "BUY")
        if parsed.intent == SELL_STOCK:
            return self._handle_trade(phone, parsed, "SELL")
        if parsed.intent == STOCK_PRICE:
            return self.responses.price(self.trading.get_price(parsed.symbol))
        if parsed.intent == MARKET_PRICES:
            return self.responses.all_prices(self.trading.list_prices())
        if parsed.intent == VIEW_PORTFOLIO:
            return self.responses.portfolio(self.trading.get_portfolio(phone))
        if parsed.intent == TRANSACTION_HISTORY:
            return self.responses.history(
                self.trading.get_order_history(
                    phone,
                    limit=parsed.limit or 10,
                    date_range=parsed.date_range,
                )
            )
        if parsed.intent == ACCOUNT_BALANCE:
            return self.responses.balance(self.trading.get_balance(phone))
        if parsed.intent == HELP:
            return self.responses.help()
        return self.responses.unknown()

    def _handle_trade(self, phone: str, parsed: ParsedCommand, order_type: str) -> str:
        preview = self.trading.preview_order(
            phone, parsed.symbol, order_type, parsed.quantity
        )
        if not preview.get("ok"):
            return preview.get("message", "The order could not be placed.")

        if self.settings.require_trade_confirmation:
            self.session.save(
                {
                    "intent": parsed.intent,
                    "symbol": parsed.symbol,
                    "quantity": parsed.quantity,
                    "order_type": order_type,
                    "awaiting_confirmation": True,
                    "missing_fields": [],
                },
            )
            return self.responses.confirmation_request(preview)

        result = self.trading.place_order(
            phone, parsed.symbol, order_type, parsed.quantity
        )
        return self.responses.order_result(result)
