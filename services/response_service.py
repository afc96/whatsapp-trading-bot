from decimal import Decimal
from typing import Dict, Iterable, List, Optional


def money(value, currency: str = "USD") -> str:
    if value is None:
        return f"{currency} 0.00"
    if isinstance(value, Decimal):
        value = float(value)
    return f"{currency} {float(value):,.2f}"


def number(value) -> str:
    if value is None:
        return "0"
    return f"{int(value):,}"


class ResponseService:
    def help(self) -> str:
        return (
            "Hi, I can help you trade and check your account via WhatsApp.\n\n"
            "Try messages like:\n"
            "• Buy 100 Econet shares\n"
            "• Sell 30 Delta shares\n"
            "• Price of CBZ\n"
            "• Show my portfolio\n"
            "• My last 10 transactions\n"
            "• How much money do I have?"
        )

    def unknown(self) -> str:
        return (
            "I didn’t quite understand that. Try: 'Buy 100 Econet', 'Price of CBZ', "
            "'Show my portfolio', 'My balance', or 'Last 10 transactions'."
        )

    def ask_missing(self, pending: Dict) -> str:
        intent = pending.get("intent")
        missing = pending.get("missing_fields", [])
        symbol = pending.get("symbol")
        quantity = pending.get("quantity")
        action = (
            "buy"
            if intent == "BUY_STOCK"
            else "sell"
            if intent == "SELL_STOCK"
            else "check"
        )

        if "symbol" in missing and "quantity" in missing:
            return f"Which stock and how many shares would you like to {action}?"
        if "symbol" in missing:
            return f"Which stock would you like to {action}{f' {number(quantity)} shares of' if quantity else ''}?"
        if "quantity" in missing:
            return f"How many {symbol or ''} shares would you like to {action}?".strip()
        return "Please provide the missing details."

    def confirmation_request(self, preview: Dict) -> str:
        action = preview["order_type"]
        instrument = preview["instrument"]
        currency = instrument.get("currency", "USD")
        return (
            f"Please confirm: {action} {number(preview['quantity'])} shares of "
            f"{instrument['name']} ({instrument['symbol']}) at approx "
            f"{money(preview['price'], currency)} each.\n"
            f"Estimated value: {money(preview['estimated_value'], currency)}.\n\n"
            "Reply YES to place the order or NO to cancel."
        )

    def order_result(self, result: Dict) -> str:
        if not result.get("ok"):
            return result.get("message", "The order could not be placed.")
        currency = result.get("currency", "USD")
        return (
            f"Done. Your {result['order_type']} order has been placed and executed.\n"
            f"Order ID: {result['order_id']}\n"
            f"{number(result['quantity'])} {result['symbol']} shares at {money(result['executed_price'], currency)} each.\n"
            f"New cash balance: {money(result.get('new_cash_balance'), currency)}"
        )

    def price(self, row: Optional[Dict]) -> str:
        if not row:
            return "I couldn't find that instrument. Please check the ticker or company name."
        currency = row.get("currency", "USD")
        change = row.get("change_pct") or 0
        sign = "+" if float(change) >= 0 else ""
        return (
            f"{row['name']} ({row['symbol']}) is trading at {money(row['last_price'], currency)}.\n"
            f"Bid: {money(row.get('bid_price'), currency)} | Ask: {money(row.get('ask_price'), currency)}\n"
            f"Change today: {sign}{float(change):.2f}%"
        )

    def all_prices(self, rows: Iterable[Dict]) -> str:
        rows = list(rows)
        if not rows:
            return "No market prices are available right now."
        lines = ["Latest market prices:"]
        for row in rows:
            currency = row.get("currency", "USD")
            lines.append(
                f"• {row['symbol']}: {money(row['last_price'], currency)} ({float(row.get('change_pct') or 0):+.2f}%)"
            )
        return "\n".join(lines)

    def portfolio(self, rows: List[Dict]) -> str:
        if not rows:
            return "You do not currently have any holdings."
        lines = ["Your portfolio:"]
        total_value = 0.0
        currency = rows[0].get("currency", "USD")
        for row in rows:
            value = float(row.get("market_value") or 0)
            total_value += value
            pnl = float(row.get("unrealised_pnl") or 0)
            lines.append(
                f"• {row['symbol']}: {number(row['quantity'])} shares | Value {money(value, currency)} | P/L {money(pnl, currency)}"
            )
        lines.append(f"Total portfolio value: {money(total_value, currency)}")
        return "\n".join(lines)

    def history(self, rows: List[Dict]) -> str:
        if not rows:
            return "I couldn't find any recent transactions for your account."
        lines = ["Recent transactions:"]
        for row in rows:
            price = row.get("executed_price") or row.get("limit_price") or 0
            currency = row.get("currency", "USD")
            placed = str(row.get("placed_at"))[:16]
            lines.append(
                f"• #{row['order_id']} {row['order_type']} {number(row['quantity'])} {row['symbol']} @ {money(price, currency)} — {row['status']} — {placed}"
            )
        return "\n".join(lines)

    def balance(self, row: Optional[Dict]) -> str:
        if not row:
            return "I couldn't find an account balance for your WhatsApp number."
        return f"Your available cash balance is {money(row['cash_balance'], row.get('currency', 'USD'))}."
