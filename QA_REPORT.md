# QA Report

Last verified: 2026-05-18

Repository: `https://github.com/afc96/whatsapp-trading-bot`
Release: `https://github.com/afc96/whatsapp-trading-bot/releases/tag/submission-v1`

## Commands run

```bash
pytest -q
python -m compileall -q app.py config.py models routes services tests scripts
./scripts/init_local_db.sh
python scripts/smoke_test.py
curl http://127.0.0.1:5050/health
curl -X POST http://127.0.0.1:5050/webhook
curl -X POST http://127.0.0.1:5050/api/orders
sh -n scripts/start_local_mssql.sh
sh -n scripts/init_local_db.sh
```

## Results

- Unit/API tests: passed.
- Python compilation: passed.
- Final cleanup scan: passed; no stale builds, caches, editor artifacts, virtual environments, or oversized files in the repo.
- Security gate: passed; no high-confidence secret patterns found.
- MSSQL schema and seed reset: passed.
- DB-backed smoke test: passed.
- Live Flask `/health`: passed.
- Twilio-style local webhook POST: passed.
- Invalid order quantity API check: passed.
- Local DB helper script syntax checks: passed.

## Smoke-tested flows

- `Hi`
- `market today`
- `How much is CBZ trading at?`
- `show me the price of ZANACO`
- `Show my portfolio`
- `How much money do I have?`
- `Show my last five transactions`
- `Buy Econet`
- `100`
- `NO`

## Coverage against judging criteria

- **NLP Accuracy:** varied phrasing, aliases, starter symbols, ZMX/C-Trade symbols, quantity extraction, date ranges, confirmations, cancellations, and partial-command clarification.
- **Feature Completeness:** all six core features are implemented end to end.
- **Database Integration:** MSSQL reads and writes are exercised by smoke tests.
- **User Experience:** WhatsApp replies are concise and confirmation-based.
- **Code Quality:** modular services, tests, setup scripts, and reproducible documentation.

## Not locally verified

- Live Twilio WhatsApp Sandbox delivery.
- Live voice-note transcription, because it requires real Twilio media URLs and an OpenAI API key.

## Final submission gate on 2026-05-18

- Re-ran `pytest -q` in a temporary virtual environment outside the repository: `9 passed`.
- Re-ran Python compilation checks: passed.
- Re-ran the local DB-backed smoke test against the Docker SQL Server container: passed.
- Re-ran cleanup and security scans before packaging: passed.
