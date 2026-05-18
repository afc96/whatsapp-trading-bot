# Approach

## Objective

The goal is to make stock-market access feel natural inside WhatsApp. The bot accepts typed or spoken investor requests, understands the intent, executes the correct MSSQL operation, and returns a plain-language response.

## Architecture

The solution is a Flask application with four main layers:

1. **Channel layer** — Twilio WhatsApp webhook receives inbound messages and sends TwiML replies.
2. **Speech/NLP layer** — voice notes are transcribed with Whisper; text is parsed into a structured command.
3. **Conversation layer** — handles confirmations, cancellations, clarifications, and routing.
4. **Trading/data layer** — performs MSSQL reads/writes for orders, portfolio, prices, transactions, and balance.

## NLP strategy

The primary NLP layer is deterministic and fast. It combines:

- intent keyword groups
- regex extraction
- stock alias matching
- fuzzy matching for minor spelling issues
- number-word handling, e.g. `five`, `thirty`, `one hundred`

This avoids over-reliance on an internet API during the demo. An optional LLM fallback is available for low-confidence/unknown messages, but all trading operations remain controlled by application code.

## Supported intents

- `BUY_STOCK`
- `SELL_STOCK`
- `VIEW_PORTFOLIO`
- `TRANSACTION_HISTORY`
- `STOCK_PRICE`
- `ACCOUNT_BALANCE`
- `HELP`
- `CONFIRM`
- `CANCEL`

## Safety and UX

Buy and sell commands use a confirmation step by default. For example, `Buy 100 Econet shares` creates a preview and asks the user to reply `YES` before the order is inserted/executed.

Partial commands are handled with clarification. For example, `Buy Econet` triggers `How many ECO shares would you like to buy?`

Responses are concise, friendly, and designed for non-technical investors.

Errors are handled at user and API boundaries. WhatsApp users receive a plain recovery message instead of technical stack traces. Local API/database failures return structured JSON errors so judges can quickly diagnose setup issues.

## Database integration

The database includes:

- `Users`
- `Accounts`
- `Instruments`
- `InstrumentAliases`
- `Prices`
- `Portfolio`
- `Orders`
- `ProcessedMessages`
- `NlpAuditLog`

The Python service uses parameterized SQL queries and transactions. Buy/sell operations update orders, balances, and portfolio holdings atomically.

## Reliability features

- Twilio retry idempotency with `ProcessedMessages`
- request-signature validation available through `.env`
- audit logs for parsed intent/entity debugging
- confirmation flow to reduce accidental trades
- local API endpoints for backup demo/testing without WhatsApp
- challenge-compatible seed data for both ZMX/C-Trade examples and starter-repo instruments
- structured API error responses for invalid inputs and database connectivity issues

## Judging criteria coverage

- **NLP Accuracy (30%)** — deterministic parser handles synonyms, aliases, ticker symbols, fuzzy matches, number words, dates, partial commands, confirmations, and cancellations.
- **Feature Completeness (25%)** — all required user actions are implemented end to end.
- **Database Integration (20%)** — all account, price, portfolio, order, idempotency, and audit flows use MSSQL-backed tables.
- **User Experience (15%)** — replies are concise, explain missing information, and require confirmation before trades.
- **Code Quality (10%)** — routes stay thin, business logic lives in services, tests cover parsing and API error behavior, and setup is documented.

## Known limitations

- The in-memory session store is suitable for a prototype/demo. Production should use Redis or a database table.
- Local `/api/*` routes are provided for judge/demo testing. A production deployment should protect, restrict, or remove these helper endpoints.
- Voice transcription requires an OpenAI API key.
- The demo executes orders immediately. A production system would submit to the real ZMX/C-Trade trading engine and await execution status.
- The seeded schema is a challenge/demo schema. If a provided MSSQL schema differs, only `services/trading_service.py` should need adaptation.
