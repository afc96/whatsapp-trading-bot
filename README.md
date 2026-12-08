# ZMX / C-Trade WhatsApp NLP Trading Bot

A WhatsApp chatbot for simulated stock trades, portfolio queries, and price lookups, built for Innovation Hub Challenge No. 2. It uses Flask, Twilio, and SQL Server.

**Submitted by:** Anesuishe F, Chinhoyi

Try the loopback demo to exercise the bot locally, or configure Twilio to test the signed WhatsApp webhook. Trades update the simulated SQL ledger.

## Challenge alignment

The submitted solution targets the PDF judging criteria directly:

- **NLP accuracy:** supports varied phrasing, abbreviations, company aliases, spelling tolerance, partial commands, and number words.
- **Feature completeness:** implements all six core features: buy, sell, portfolio, transaction history, stock price, and account balance.
- **Database integration:** performs MSSQL reads/writes with parameterized queries, transactions, idempotency, and audit logs.
- **User experience:** returns short WhatsApp-friendly responses with confirmations and clarification prompts.
- **Code quality:** uses small Flask routes, service-layer modules, tests, setup scripts, and reproducible documentation.

## Core features

- Buy stocks with confirmation flow
- Sell stocks with holdings validation
- View portfolio
- View transaction history with limits/date phrases
- Check current stock price
- Check account/cash balance
- Voice-note transcription through OpenAI Whisper
- Hybrid NLP: local deterministic parser plus optional LLM fallback
- Clarification flow for partial commands, e.g. `buy Econet`
- Twilio retry idempotency via `ProcessedMessages`
- NLP audit logging for demo/debugging

## Project structure

- `app.py` — Flask application factory and service wiring
- `routes/webhook.py` — Twilio WhatsApp webhook
- `routes/api.py` — local testing endpoints
- `services/nlp_service.py` — intent detection/entity extraction
- `services/bot_service.py` — conversation routing, confirmations, clarifications
- `services/trading_service.py` — MSSQL-backed trading/account operations
- `services/speech_service.py` — Twilio media download and Whisper transcription
- `services/response_service.py` — investor-friendly WhatsApp formatting
- `database/` — SQL Server schema, demo seed data, and upgrade migrations
- `tests/` — NLP, Flask, media policy, and SQL Server concurrency tests

## Reviewer proof pack

- [Architecture and trade safety](APPROACH.md)
- [Demo walkthrough](DEMO_SCRIPT.md)
- [Error handling and retries](ERROR_HANDLING.md)
- [QA results and verification limits](QA_REPORT.md)

The original challenge build is available as [submission-v1](https://github.com/afc96/whatsapp-trading-bot/releases/tag/submission-v1).

## Setup

1. Create a virtual environment and install dependencies.

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Configure environment variables.

```bash
cp .env.example .env
```

Edit `.env` with your MSSQL, Twilio, and optional OpenAI credentials.

3. Create and seed a fresh demo database. The schema script drops and recreates tables in `Chatbot`. For an existing database, follow the upgrade steps below.

If you are using a local Docker SQL Server, first open Docker Desktop, then run:

```bash
./scripts/start_local_mssql.sh
./scripts/init_local_db.sh
```

For a fresh disposable challenge instance, configure its connection in `.env` and run these scripts in order:

```text
database/schema.sql
database/seed_data.sql
database/stored_procedures.sql
```

4. Start the local demo on loopback.

```bash
APP_ENV=development ENABLE_DEMO_API=true python app.py
```

5. Confirm health.

```bash
curl http://localhost:5050/health
```

### Upgrade an existing database

Stop older app workers so all webhook requests use the same transaction rules. With `SQLCMDSERVER`, `SQLCMDUSER`, `SQLCMDDBNAME`, and `SQLCMDPASSWORD` set for the existing database, run:

```bash
sqlcmd -b -S "${SQLCMDSERVER:?}" -U "${SQLCMDUSER:?}" -d "${SQLCMDDBNAME:?}" \
  -i database/migrations/001_bot_sessions.sql
```

Start the updated workers after the migration succeeds. Existing receipts and ledger records are preserved. Users with a confirmation pending in an old worker need to restart that trade.

## Twilio WhatsApp setup

Choose a public HTTPS tunnel URL and configure it in `TWILIO_WEBHOOK_URL`, including the exact `/webhook` path. Set `TWILIO_AUTH_TOKEN` in the local environment or untracked `.env`. Start the dedicated webhook listener and run ngrok in a separate terminal.

```bash
APP_ENV=tunnel ENABLE_DEMO_API=false FLASK_DEBUG=false TWILIO_VALIDATE_REQUESTS=true PORT=5051 python app.py
ngrok http 5051
```

In the Twilio Console WhatsApp Sandbox, set the incoming message webhook to:

```text
https://YOUR-NGROK-DOMAIN.ngrok-free.app/webhook
```

Use HTTP `POST` and the same URL in both places. The app verifies the signature against that configured external URL even though the tunnel forwards to HTTP on loopback. Point the tunnel only at port 5051. Keep port 5050 for local API testing with disposable data. A production WSGI deployment should use `APP_ENV=production`, the same signature settings, and external routing for the signed webhook.

## Local API testing

Parse NLP only:

```bash
curl -X POST http://localhost:5050/api/nlp \
  -H "Content-Type: application/json" \
  -d '{"text":"Buy 100 Econet shares"}'
```

Simulate a WhatsApp text message without Twilio:

```bash
curl -X POST http://localhost:5050/api/message \
  -H "Content-Type: application/json" \
  -d '{"phone":"+263771000001","text":"Price of CBZ"}'
```

Useful endpoints:

- `GET /api/prices`
- `GET /api/prices/CBZ`
- `GET /api/portfolio/+263771000001`
- `GET /api/balance/+263771000001`
- `GET /api/orders/+263771000001?limit=10`
- `POST /api/orders`

## WhatsApp examples

Try these messages:

- `Buy 100 Econet shares`
- `Sell my 30 Delta shares`
- `How much is CBZ trading at?`
- `Show my portfolio`
- `Show my last five transactions`
- `What did I buy this week?`
- `How much money do I have?`
- `Buy Econet` then reply `100`
- `show me the price of ZANACO`
- `I want to buy 200 shares of ZSUG`

## Voice support

Voice transcription uses OpenAI Whisper. Set these values in the webhook environment:

- `TWILIO_ACCOUNT_SID`
- `OPENAI_API_KEY`
- `ENABLE_VOICE=true`

The webhook downloads media for the signed message and configured Twilio account. It allows one HTTPS redirect to Twilio's secured media CDN and sends Twilio credentials only to the API origin. The download is capped at 16 MiB. [Twilio media authentication](https://help.twilio.com/articles/223183748-How-to-protect-media-access-with-HTTP-basic-authentication-for-Programmable-Messaging)

## LLM fallback

The rule-based NLP parser is the primary parser. Optional LLM fallback can be enabled with:

```text
ENABLE_LLM_FALLBACK=true
OPENAI_API_KEY=...
```

This is only used when the local parser cannot classify the message.

## Tests

Run the automated tests:

```bash
python -m pytest -q -m "not sql_server"
```

Run the SQL Server concurrency, rollback, and migration tests with ODBC Driver 18 and a disposable SQL Server instance. Supply the instance's password through `MSSQL_SA_PASSWORD` in the environment. The fixture creates and drops its own uniquely named database.

```bash
MSSQL_TEST_SERVER=127.0.0.1,11433 python -m pytest -q -m sql_server
```

## Demo user

The seed data includes two ready-to-demo users:

```text
+263771000001
+260971000001
```

`+263771000001` demonstrates the ZMX/C-Trade examples from the challenge PDF. `+260971000001` keeps compatibility with the original starter-repo examples such as ZANACO, ZSUG, and ZCCM.

## Submission hygiene

Do not commit `.env`, `venv/`, `__pycache__/`, `.pytest_cache/`, logs, screenshots, or local database artifacts. The included `.gitignore` is set up for this.
