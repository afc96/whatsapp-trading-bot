from decimal import Decimal
from typing import Dict, List, Optional

from models.db import Database


def _as_float(value) -> float:
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


class TradingService:
    def __init__(self, db: Database, settings):
        self.db = db
        self.settings = settings

    @staticmethod
    def normalize_phone(phone: str) -> str:
        phone = (phone or "").strip()
        if phone.startswith("whatsapp:"):
            phone = phone.replace("whatsapp:", "", 1)
        return phone.strip()

    @staticmethod
    def _row_to_dict(cursor, row) -> Optional[Dict]:
        if not row:
            return None
        columns = [column[0] for column in cursor.description]
        return {columns[index]: row[index] for index in range(len(columns))}

    @classmethod
    def _rows_to_dicts(cls, cursor, rows) -> List[Dict]:
        return [cls._row_to_dict(cursor, row) for row in rows]

    def _get_or_create_user(self, cursor, phone: str) -> Optional[Dict]:
        phone = self.normalize_phone(phone)
        cursor.execute(
            "SELECT user_id, phone_number, full_name FROM dbo.Users WHERE phone_number = ? AND is_active = 1",
            phone,
        )
        row = cursor.fetchone()
        if row:
            return self._row_to_dict(cursor, row)

        if not self.settings.auto_create_demo_users:
            return None

        cursor.execute(
            "INSERT INTO dbo.Users (phone_number, full_name) OUTPUT INSERTED.user_id VALUES (?, ?)",
            phone,
            f"WhatsApp User {phone[-4:] if len(phone) >= 4 else phone}",
        )
        user_id = cursor.fetchone()[0]
        cursor.execute(
            "INSERT INTO dbo.Accounts (user_id, cash_balance, currency) VALUES (?, ?, 'USD')",
            user_id,
            self.settings.default_demo_cash_balance,
        )
        return {"user_id": user_id, "phone_number": phone, "full_name": "WhatsApp User"}

    def _get_instrument(self, cursor, symbol_or_alias: str) -> Optional[Dict]:
        value = (symbol_or_alias or "").strip().upper()
        cursor.execute(
            """
            SELECT instrument_id, symbol, name, sector, currency
            FROM dbo.Instruments
            WHERE symbol = ? AND is_active = 1
            """,
            value,
        )
        row = cursor.fetchone()
        if row:
            return self._row_to_dict(cursor, row)

        cursor.execute(
            """
            SELECT i.instrument_id, i.symbol, i.name, i.sector, i.currency
            FROM dbo.InstrumentAliases a
            JOIN dbo.Instruments i ON i.instrument_id = a.instrument_id
            WHERE UPPER(a.alias) = UPPER(?) AND i.is_active = 1
            """,
            symbol_or_alias,
        )
        row = cursor.fetchone()
        return self._row_to_dict(cursor, row)

    def _latest_price(self, cursor, instrument_id: int) -> Optional[Dict]:
        cursor.execute(
            """
            SELECT TOP 1 price_id, bid_price, ask_price, last_price, change_pct, volume, recorded_at
            FROM dbo.Prices
            WHERE instrument_id = ?
            ORDER BY recorded_at DESC
            """,
            instrument_id,
        )
        return self._row_to_dict(cursor, cursor.fetchone())

    def get_processed_response(self, message_sid: Optional[str]) -> Optional[str]:
        if not message_sid:
            return None
        try:
            with self.db.connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT response_text FROM dbo.ProcessedMessages WHERE message_sid = ?",
                    message_sid,
                )
                row = cursor.fetchone()
                return row[0] if row else None
        except Exception:
            return None

    def save_processed_response(
        self, message_sid: Optional[str], phone: str, response_text: str
    ) -> None:
        if not message_sid:
            return
        try:
            with self.db.connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    IF NOT EXISTS (SELECT 1 FROM dbo.ProcessedMessages WHERE message_sid = ?)
                    INSERT INTO dbo.ProcessedMessages (message_sid, phone_number, response_text)
                    VALUES (?, ?, ?)
                    """,
                    message_sid,
                    message_sid,
                    self.normalize_phone(phone),
                    response_text,
                )
                conn.commit()
        except Exception:
            pass

    def audit(self, phone: str, text: str, parsed: Dict, response_text: str) -> None:
        try:
            with self.db.connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO dbo.NlpAuditLog
                    (phone_number, message_text, intent, symbol, quantity, confidence, source, response_text)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    self.normalize_phone(phone),
                    text,
                    parsed.get("intent"),
                    parsed.get("symbol"),
                    parsed.get("quantity"),
                    parsed.get("confidence"),
                    parsed.get("source"),
                    response_text,
                )
                conn.commit()
        except Exception:
            pass

    def list_prices(self) -> List[Dict]:
        with self.db.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT i.symbol, i.name, i.currency, p.bid_price, p.ask_price, p.last_price,
                       p.change_pct, p.volume, p.recorded_at
                FROM dbo.Instruments i
                CROSS APPLY (
                    SELECT TOP 1 *
                    FROM dbo.Prices px
                    WHERE px.instrument_id = i.instrument_id
                    ORDER BY px.recorded_at DESC
                ) p
                WHERE i.is_active = 1
                ORDER BY i.symbol
                """
            )
            return self._rows_to_dicts(cursor, cursor.fetchall())

    def get_price(self, symbol: str) -> Optional[Dict]:
        with self.db.connection() as conn:
            cursor = conn.cursor()
            instrument = self._get_instrument(cursor, symbol)
            if not instrument:
                return None
            price = self._latest_price(cursor, instrument["instrument_id"])
            if not price:
                return None
            return {**instrument, **price}

    def get_balance(self, phone: str) -> Optional[Dict]:
        phone = self.normalize_phone(phone)
        with self.db.connection() as conn:
            cursor = conn.cursor()
            user = self._get_or_create_user(cursor, phone)
            if not user:
                return None
            cursor.execute(
                """
                SELECT a.cash_balance, a.currency, a.updated_at
                FROM dbo.Accounts a
                WHERE a.user_id = ?
                """,
                user["user_id"],
            )
            row = cursor.fetchone()
            conn.commit()
            return self._row_to_dict(cursor, row)

    def get_portfolio(self, phone: str) -> List[Dict]:
        phone = self.normalize_phone(phone)
        with self.db.connection() as conn:
            cursor = conn.cursor()
            user = self._get_or_create_user(cursor, phone)
            if not user:
                return []
            cursor.execute(
                """
                SELECT i.symbol, i.name, i.currency, pf.quantity, pf.avg_cost, pf.total_invested,
                       p.last_price,
                       CAST(p.last_price * pf.quantity AS DECIMAL(18,4)) AS market_value,
                       CAST((p.last_price - pf.avg_cost) * pf.quantity AS DECIMAL(18,4)) AS unrealised_pnl,
                       CASE WHEN pf.avg_cost > 0
                            THEN ROUND(((p.last_price - pf.avg_cost) / pf.avg_cost) * 100, 2)
                            ELSE 0 END AS return_pct
                FROM dbo.Portfolio pf
                JOIN dbo.Instruments i ON i.instrument_id = pf.instrument_id
                CROSS APPLY (
                    SELECT TOP 1 last_price
                    FROM dbo.Prices px
                    WHERE px.instrument_id = pf.instrument_id
                    ORDER BY px.recorded_at DESC
                ) p
                WHERE pf.user_id = ? AND pf.quantity > 0
                ORDER BY i.symbol
                """,
                user["user_id"],
            )
            rows = cursor.fetchall()
            conn.commit()
            return self._rows_to_dicts(cursor, rows)

    def get_order_history(
        self, phone: str, limit: int = 10, date_range: Optional[str] = None
    ) -> List[Dict]:
        phone = self.normalize_phone(phone)
        limit = min(max(int(limit or 10), 1), 50)
        date_clause = ""
        if date_range == "today":
            date_clause = "AND o.placed_at >= CONVERT(date, SYSUTCDATETIME())"
        elif date_range == "this_week":
            date_clause = "AND o.placed_at >= DATEADD(day, -7, SYSUTCDATETIME())"
        elif date_range == "last_week":
            date_clause = "AND o.placed_at >= DATEADD(day, -14, SYSUTCDATETIME()) AND o.placed_at < DATEADD(day, -7, SYSUTCDATETIME())"
        elif date_range == "this_month":
            date_clause = "AND o.placed_at >= DATEADD(day, -31, SYSUTCDATETIME())"
        elif date_range == "last_month":
            date_clause = "AND o.placed_at >= DATEADD(day, -62, SYSUTCDATETIME()) AND o.placed_at < DATEADD(day, -31, SYSUTCDATETIME())"

        with self.db.connection() as conn:
            cursor = conn.cursor()
            user = self._get_or_create_user(cursor, phone)
            if not user:
                return []
            cursor.execute(
                f"""
                SELECT TOP ({limit}) o.order_id, i.symbol, i.currency, o.order_type, o.quantity,
                       o.limit_price, o.executed_price, o.status, o.placed_at, o.executed_at
                FROM dbo.Orders o
                JOIN dbo.Instruments i ON i.instrument_id = o.instrument_id
                WHERE o.user_id = ? {date_clause}
                ORDER BY o.placed_at DESC
                """,
                user["user_id"],
            )
            rows = cursor.fetchall()
            conn.commit()
            return self._rows_to_dicts(cursor, rows)

    def preview_order(
        self, phone: str, symbol: str, order_type: str, quantity: int
    ) -> Dict:
        order_type = order_type.upper()
        quantity = int(quantity or 0)
        if quantity <= 0:
            return {"ok": False, "message": "Quantity must be greater than zero."}

        with self.db.connection() as conn:
            cursor = conn.cursor()
            user = self._get_or_create_user(cursor, phone)
            if not user:
                return {
                    "ok": False,
                    "message": "User not found. Please register first.",
                }
            instrument = self._get_instrument(cursor, symbol)
            if not instrument:
                return {
                    "ok": False,
                    "message": f"I couldn't find instrument '{symbol}'.",
                }
            price = self._latest_price(cursor, instrument["instrument_id"])
            if not price:
                return {
                    "ok": False,
                    "message": f"No price is available for {instrument['symbol']}.",
                }

            execution_price = (
                price["ask_price"] if order_type == "BUY" else price["bid_price"]
            )
            estimated_value = _as_float(execution_price) * quantity

            if order_type == "BUY":
                cursor.execute(
                    "SELECT cash_balance FROM dbo.Accounts WHERE user_id = ?",
                    user["user_id"],
                )
                balance_row = cursor.fetchone()
                cash_balance = _as_float(balance_row[0]) if balance_row else 0.0
                if cash_balance < estimated_value:
                    return {
                        "ok": False,
                        "message": f"Insufficient cash. Estimated value is {instrument['currency']} {estimated_value:,.2f}, but your balance is {instrument['currency']} {cash_balance:,.2f}.",
                    }
            elif order_type == "SELL":
                cursor.execute(
                    "SELECT quantity FROM dbo.Portfolio WHERE user_id = ? AND instrument_id = ?",
                    user["user_id"],
                    instrument["instrument_id"],
                )
                row = cursor.fetchone()
                held = int(row[0]) if row else 0
                if held < quantity:
                    return {
                        "ok": False,
                        "message": f"Insufficient holdings. You hold {held} {instrument['symbol']} shares, so I cannot sell {quantity}.",
                    }
            else:
                return {"ok": False, "message": "Order type must be BUY or SELL."}

            conn.commit()
            return {
                "ok": True,
                "order_type": order_type,
                "quantity": quantity,
                "instrument": instrument,
                "price": execution_price,
                "estimated_value": estimated_value,
            }

    def place_order(
        self, phone: str, symbol: str, order_type: str, quantity: int
    ) -> Dict:
        phone = self.normalize_phone(phone)
        order_type = order_type.upper()
        quantity = int(quantity or 0)
        if quantity <= 0:
            return {"ok": False, "message": "Quantity must be greater than zero."}

        with self.db.connection() as conn:
            cursor = conn.cursor()
            try:
                # Balance, holdings, and order insertion are committed together so
                # a failed order cannot leave the demo account half-updated.
                user = self._get_or_create_user(cursor, phone)
                if not user:
                    return {
                        "ok": False,
                        "message": "User not found. Please register first.",
                    }
                instrument = self._get_instrument(cursor, symbol)
                if not instrument:
                    return {"ok": False, "message": f"Instrument not found: {symbol}"}
                price = self._latest_price(cursor, instrument["instrument_id"])
                if not price:
                    return {
                        "ok": False,
                        "message": f"No market price is available for {instrument['symbol']}.",
                    }

                execution_price = (
                    price["ask_price"] if order_type == "BUY" else price["bid_price"]
                )
                gross_value = Decimal(str(execution_price)) * Decimal(quantity)

                cursor.execute(
                    "SELECT account_id, cash_balance, currency FROM dbo.Accounts WHERE user_id = ?",
                    user["user_id"],
                )
                account = self._row_to_dict(cursor, cursor.fetchone())
                if not account:
                    return {"ok": False, "message": "Account balance record not found."}

                if order_type == "BUY":
                    if Decimal(str(account["cash_balance"])) < gross_value:
                        return {
                            "ok": False,
                            "message": f"Insufficient cash. You need {instrument['currency']} {_as_float(gross_value):,.2f}, but your balance is {instrument['currency']} {_as_float(account['cash_balance']):,.2f}.",
                        }
                    cursor.execute(
                        "UPDATE dbo.Accounts SET cash_balance = cash_balance - ?, updated_at = SYSUTCDATETIME() WHERE account_id = ?",
                        gross_value,
                        account["account_id"],
                    )
                    cursor.execute(
                        "SELECT quantity, total_invested FROM dbo.Portfolio WHERE user_id = ? AND instrument_id = ?",
                        user["user_id"],
                        instrument["instrument_id"],
                    )
                    holding = self._row_to_dict(cursor, cursor.fetchone())
                    if holding:
                        new_qty = int(holding["quantity"]) + quantity
                        new_invested = (
                            Decimal(str(holding["total_invested"])) + gross_value
                        )
                        new_avg = new_invested / Decimal(new_qty)
                        cursor.execute(
                            """
                            UPDATE dbo.Portfolio
                            SET quantity = ?, total_invested = ?, avg_cost = ?, updated_at = SYSUTCDATETIME()
                            WHERE user_id = ? AND instrument_id = ?
                            """,
                            new_qty,
                            new_invested,
                            new_avg,
                            user["user_id"],
                            instrument["instrument_id"],
                        )
                    else:
                        cursor.execute(
                            """
                            INSERT INTO dbo.Portfolio (user_id, instrument_id, quantity, avg_cost, total_invested)
                            VALUES (?, ?, ?, ?, ?)
                            """,
                            user["user_id"],
                            instrument["instrument_id"],
                            quantity,
                            execution_price,
                            gross_value,
                        )
                elif order_type == "SELL":
                    cursor.execute(
                        "SELECT quantity, avg_cost, total_invested FROM dbo.Portfolio WHERE user_id = ? AND instrument_id = ?",
                        user["user_id"],
                        instrument["instrument_id"],
                    )
                    holding = self._row_to_dict(cursor, cursor.fetchone())
                    held = int(holding["quantity"]) if holding else 0
                    if held < quantity:
                        return {
                            "ok": False,
                            "message": f"Insufficient holdings. You hold {held} {instrument['symbol']} shares.",
                        }
                    remaining_qty = held - quantity
                    if remaining_qty == 0:
                        cursor.execute(
                            "DELETE FROM dbo.Portfolio WHERE user_id = ? AND instrument_id = ?",
                            user["user_id"],
                            instrument["instrument_id"],
                        )
                    else:
                        avg_cost = Decimal(str(holding["avg_cost"]))
                        cursor.execute(
                            """
                            UPDATE dbo.Portfolio
                            SET quantity = ?, total_invested = ?, updated_at = SYSUTCDATETIME()
                            WHERE user_id = ? AND instrument_id = ?
                            """,
                            remaining_qty,
                            avg_cost * Decimal(remaining_qty),
                            user["user_id"],
                            instrument["instrument_id"],
                        )
                    cursor.execute(
                        "UPDATE dbo.Accounts SET cash_balance = cash_balance + ?, updated_at = SYSUTCDATETIME() WHERE account_id = ?",
                        gross_value,
                        account["account_id"],
                    )
                else:
                    return {"ok": False, "message": "Order type must be BUY or SELL."}

                cursor.execute(
                    """
                    INSERT INTO dbo.Orders
                    (user_id, instrument_id, order_type, quantity, limit_price, executed_price, status, notes, executed_at)
                    OUTPUT INSERTED.order_id
                    VALUES (?, ?, ?, ?, NULL, ?, 'EXECUTED', ?, SYSUTCDATETIME())
                    """,
                    user["user_id"],
                    instrument["instrument_id"],
                    order_type,
                    quantity,
                    execution_price,
                    "Executed by WhatsApp NLP chatbot demo",
                )
                order_id = cursor.fetchone()[0]
                cursor.execute(
                    "SELECT cash_balance FROM dbo.Accounts WHERE account_id = ?",
                    account["account_id"],
                )
                new_balance = cursor.fetchone()[0]
                conn.commit()
                return {
                    "ok": True,
                    "order_id": order_id,
                    "order_type": order_type,
                    "symbol": instrument["symbol"],
                    "quantity": quantity,
                    "executed_price": execution_price,
                    "currency": instrument["currency"],
                    "new_cash_balance": new_balance,
                }
            except Exception:
                conn.rollback()
                raise
