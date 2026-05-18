# ZMX / C-Trade WhatsApp NLP Trading Bot

A competition-ready implementation for the Innovation Hub Challenge No. 2: a WhatsApp NLP chatbot module for conversational stock trading.

**Submitted by:** Anesuishe F, Chinhoyi

The bot supports text and voice WhatsApp prompts, extracts intent/entities, performs MSSQL reads/writes, and returns friendly WhatsApp responses.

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
- `database/` — MSSQL schema, seed data, optional stored procedures
- `tests/` — NLP, response formatting, and API error-handling tests

## Reviewer proof pack

- `APPROACH.md` explains the architecture, NLP strategy, trade safety, and limitations.
- `ERROR_HANDLING.md` documents user-facing and API/database failure behavior.
- `QA_REPORT.md` records the commands and flows verified before submission.
- `SUBMISSION_CHECKLIST.md` lists the final GitHub/zip hygiene checks.

GitHub submission proof:

- Repository: `https://github.com/afc96/whatsapp-trading-bot`
- Final release: `https://github.com/afc96/whatsapp-trading-bot/releases/tag/submission-v1`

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

3. Create and seed the MSSQL database.

If you are using a local Docker SQL Server, first open Docker Desktop, then run:

```bash
./scripts/start_local_mssql.sh
./scripts/init_local_db.sh
```

If you are using the provided challenge MSSQL database, update `.env` with the provided credentials and run these scripts against that server in order:

```text
database/schema.sql
database/seed_data.sql
database/stored_procedures.sql
```

4. Start the Flask app.

```bash
python app.py
```

5. Confirm health.

```bash
curl http://localhost:5050/health
```

## Twilio WhatsApp setup

Expose the local app:

```bash
ngrok http 5050
```

In the Twilio Console WhatsApp Sandbox, set the incoming message webhook to:

```text
https://YOUR-NGROK-DOMAIN.ngrok-free.app/webhook
```

Use HTTP `POST`.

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

Voice transcription uses OpenAI Whisper. Set:

- `OPENAI_API_KEY`
- `ENABLE_VOICE=true`

The webhook downloads the Twilio media URL, transcribes it, and sends the resulting text through the same NLP pipeline.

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
pytest -q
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
