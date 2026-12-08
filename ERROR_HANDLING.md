# Error Handling Guide

This project is designed so demo failures are diagnosable and user-facing replies stay calm.

## WhatsApp webhook

- Invalid Twilio signatures return HTTP `403`.
- Missing or invalid WhatsApp sender and message IDs return HTTP `400` after signature verification.
- Voice-note transcription failures record a TwiML reply asking the user to type the command or send a new voice note.
- Database failures return HTTP `503`. SQL rolls back an incomplete trade and its pending-session change before the next delivery can execute it.
- Each completed `MessageSid` returns its stored reply to the original sender. The receipt and ledger changes commit together.

## Local API

- Invalid order payloads return HTTP `400` with JSON.
- Database connectivity failures return HTTP `503` with `error: database_unavailable`.
- Order history limits are clamped to a safe range of 1 to 50.

## Trading safety

- Buy and sell actions preview the order before execution.
- With confirmation enabled, `YES` consumes one unexpired pending order.
- `NO`, `cancel`, or `stop` clears the pending order.
- Buy orders validate cash balance.
- Sell orders validate holdings.
- Trade execution locks the account before checking cash or holdings, then commits the balance, holdings, and order together.

## Demo recovery checklist

1. Check `curl http://localhost:5050/health`.
2. Check SQL Server is listening on `127.0.0.1:1433`.
3. Use the schema initializer only for a fresh or disposable database. Apply the additive migration to an existing database.
4. Use the opt-in loopback demo's `/api/message` if Twilio or ngrok is unavailable.
