# Error Handling Guide

This project is designed so demo failures are diagnosable and user-facing replies stay calm.

## WhatsApp webhook

- Invalid Twilio signatures return HTTP `403`.
- Voice-note transcription failures return a normal TwiML reply asking the user to type the command or retry the voice note.
- Trading/database exceptions are logged server-side and converted to a plain WhatsApp recovery message.
- Twilio retries are deduplicated by `MessageSid` in `ProcessedMessages`.

## Local API

- Invalid order payloads return HTTP `400` with JSON.
- Database connectivity failures return HTTP `503` with `error: database_unavailable`.
- Order history limits are clamped to a safe range of 1 to 50.

## Trading safety

- Buy and sell actions preview the order before execution.
- A trade is placed only after `YES`.
- `NO`, `cancel`, or `stop` clears the pending order.
- Buy orders validate cash balance.
- Sell orders validate holdings.
- Balance, holdings, and order insertion are committed in one transaction.

## Demo recovery checklist

1. Check `curl http://localhost:5050/health`.
2. Check SQL Server is listening on `127.0.0.1:1433`.
3. Run `./scripts/init_local_db.sh` if seed data is missing.
4. Use `/api/message` as a backup if Twilio or ngrok is unavailable.
5. Disable `TWILIO_VALIDATE_REQUESTS` for local simulated webhook tests.
