# Verification results

The [12 December 2026 run](https://github.com/afc96/whatsapp-trading-bot/actions/runs/48969446658) passed both test groups on commit `cb7aaca0`. The groups are selected separately, so each test counts once.

| Test group | Passed | What to inspect |
| --- | ---: | --- |
| Python and Flask | 40 | [Webhook boundaries](tests/test_public_boundaries.py), [media handling](tests/test_speech_service.py) and [local database setup](tests/test_local_db.py) |
| SQL Server | 12 | [Concurrent confirmations](tests/test_sql_server.py#L130-L145), account updates, rollback and migration behaviour |

Run the [test commands](README.md#tests) to reproduce each group. The separate check for tracked files does not contribute to these 52 tests.

The tests use synthetic records and simulated requests. Live WhatsApp delivery, real voice transcription and the public tunnel still require separate verification.

## Earlier results

On 8 December 2026, `python -m pytest -q -p no:cacheprovider` passed 49 tests with `MSSQL_TEST_SERVER` set to a disposable SQL Server instance. The run included 37 non-database tests and 12 SQL Server integration tests.

- Flask tests verified public route isolation, signed webhook handling, and rejection of invalid order quantities.
- Media tests verified destination restrictions, credential handling across redirects, and the streamed size limit. A separate mocked upload exercised the pinned OpenAI SDK.
- SQL Server tests verified duplicate webhook delivery, concurrent confirmations, buy and sell balance checks, receipt-write rollback, and preservation of existing data across the additive migration.
- Python sources compiled. The GitHub Actions workflow passed YAML and shell syntax checks. The SQL Server readiness command was checked against the test image.

Live WhatsApp delivery, Twilio media retrieval, OpenAI transcription, and public ingress still require deployment verification. See the [test commands](README.md#tests) for local checks.

## Original challenge submission

The following results cover the 18 May 2026 submission release.

Repository: `https://github.com/afc96/whatsapp-trading-bot`
Release: `https://github.com/afc96/whatsapp-trading-bot/releases/tag/submission-v1`

The original submission used a smaller suite. Its [tagged QA report](https://github.com/afc96/whatsapp-trading-bot/blob/submission-v1/QA_REPORT.md) preserves the checks and commands from that version. Use the [current setup](README.md#setup) for a new checkout.
