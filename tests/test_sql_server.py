import os
import re
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from decimal import Decimal
from itertools import count
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pyodbc
import pytest
from twilio.request_validator import RequestValidator

from app import create_app
from config import settings


pytestmark = pytest.mark.sql_server
DATABASE = Path(__file__).resolve().parents[1] / "database"
PHONES = count(1)


def run_sql_script(conn, sql):
    with closing(conn.cursor()) as cursor:
        for batch in re.split(r"(?im)^GO\s*$", sql):
            if batch.strip():
                cursor.execute(batch)
                while cursor.nextset():
                    pass


@pytest.fixture(scope="module")
def sql_settings():
    server = os.environ.get("MSSQL_TEST_SERVER")
    if not server:
        pytest.skip("Set MSSQL_TEST_SERVER to run against disposable SQL Server.")
    name = "BotTest_" + uuid4().hex
    admin = replace(
        settings, db_server=server, db_database="master", db_driver="ODBC Driver 18 for SQL Server",
        db_username=os.environ.get("MSSQL_TEST_USER", "sa"),
        db_password=os.environ["MSSQL_SA_PASSWORD"], db_trusted_connection=False,
        db_encrypt="yes", db_trust_server_certificate="yes",
    )
    # Only this uniquely named test database is created or removed.
    with closing(pyodbc.connect(admin.odbc_connection_string(), autocommit=True, timeout=8)) as conn:
        conn.timeout = 15
        try:
            run_sql_script(conn, (DATABASE / "schema.sql").read_text().replace("Chatbot", name))
            conn.execute(
                """
                INSERT INTO dbo.Instruments (symbol, name) VALUES ('ECO', 'Econet');
                INSERT INTO dbo.Prices (instrument_id, bid_price, ask_price, last_price)
                SELECT instrument_id, 4, 5, 5 FROM dbo.Instruments WHERE symbol = 'ECO';
                """
            )
            yield replace(
                admin, db_database=name, environment="tunnel", enable_demo_api=False,
                flask_debug=False, twilio_validate_requests=True,
                twilio_webhook_url="https://bot.example/webhook", twilio_auth_token="test-token",
                require_trade_confirmation=True, auto_create_demo_users=False,
                enable_llm_fallback=False, enable_voice=False, session_ttl_seconds=600,
            )
        finally:
            run_sql_script(conn, f"""
                USE master;
                IF DB_ID('{name}') IS NOT NULL
                BEGIN
                    ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
                    DROP DATABASE [{name}];
                END;
            """)


@pytest.fixture
def app(sql_settings):
    return create_app(sql_settings)


def account(app, *, cash=100, shares=0):
    phone = f"+1555010{next(PHONES):04d}"
    with app.extensions["db"].connection() as conn:
        cursor = conn.cursor()
        user = cursor.execute(
            "INSERT INTO dbo.Users (phone_number, full_name) OUTPUT INSERTED.user_id VALUES (?, 'Test')",
            phone,
        ).fetchone()[0]
        cursor.execute("INSERT INTO dbo.Accounts (user_id, cash_balance) VALUES (?, ?)", user, cash)
        if shares:
            cursor.execute(
                """
                INSERT INTO dbo.Portfolio (user_id, instrument_id, quantity, avg_cost, total_invested)
                SELECT ?, instrument_id, ?, 5, ? FROM dbo.Instruments WHERE symbol = 'ECO'
                """,
                user, shares, shares * 5,
            )
        conn.commit()
    return phone, user


def ledger(app, user):
    db = app.extensions["db"]
    account = db.fetch_one("SELECT cash_balance FROM dbo.Accounts WHERE user_id = ?", [user])
    position = db.fetch_one("SELECT quantity FROM dbo.Portfolio WHERE user_id = ?", [user])
    orders = db.fetch_all("SELECT order_id FROM dbo.Orders WHERE user_id = ?", [user])
    return account["cash_balance"], position["quantity"] if position else 0, len(orders)


def send(app, phone, text, sid=None):
    env = app.extensions["settings"]
    form = {"From": "whatsapp:" + phone, "Body": text, "MessageSid": sid or "SM" + uuid4().hex}
    signature = RequestValidator(env.twilio_auth_token).compute_signature(env.twilio_webhook_url, form)
    with app.test_client() as client:
        return client.post("/webhook", data=form, headers={"X-Twilio-Signature": signature})


def race(first, second):
    ready = Barrier(2, timeout=5)

    def run(operation):
        ready.wait()
        return operation()

    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = [pool.submit(run, operation) for operation in (first, second)]
        return [request.result(timeout=15) for request in requests]


def test_duplicate_confirmation_and_lost_response_replay(app, sql_settings):
    phone, user = account(app)
    worker = create_app(sql_settings)
    prompt_sid = "SM" + uuid4().hex
    prompt = send(app, phone, "buy 2 ECO", prompt_sid)
    assert b"Please confirm" in prompt.data
    assert send(worker, phone, "buy 2 ECO", prompt_sid).data == prompt.data
    sid = "SM" + uuid4().hex
    a, b = race(lambda: send(app, phone, "YES", sid), lambda: send(worker, phone, "YES", sid))
    assert a.status_code == b.status_code == 200
    assert a.data == b.data and b"Order ID" in a.data
    assert send(create_app(sql_settings), phone, "YES", sid).data == a.data
    assert send(worker, phone, "buy 2 ECO", prompt_sid).data == prompt.data
    assert b"nothing waiting" in send(worker, phone, "YES").data
    assert send(worker, "+15550109999", "YES", sid).status_code == 400
    assert ledger(app, user) == (Decimal(90), 2, 1)


def test_immediate_trade_replays_once(sql_settings):
    worker = create_app(replace(sql_settings, require_trade_confirmation=False))
    phone, user = account(worker)
    sid = "SM" + uuid4().hex
    command = lambda: send(worker, phone, "buy 2 ECO", sid)
    a, b = race(command, command)
    assert a.status_code == b.status_code == 200
    assert a.data == b.data and b"Order ID" in a.data
    assert ledger(worker, user) == (90, 2, 1)


def test_demo_clarification_and_cancellation(sql_settings):
    demo = create_app(replace(sql_settings, environment="development", enable_demo_api=True))
    phone, user = account(demo)
    client = demo.test_client()
    for command, expected in [("buy ECO", "How many"), ("2", "Please confirm"), ("NO", "Cancelled")]:
        response = client.post("/api/message", json={"phone": phone, "text": command})
        assert response.status_code == 200
        assert expected in response.get_json()["reply"]
    assert ledger(demo, user) == (100, 0, 0)


def test_distinct_confirmations_consume_one_intent(app, sql_settings):
    phone, user = account(app)
    worker = create_app(sql_settings)
    assert b"Please confirm" in send(app, phone, "buy 2 ECO").data
    replies = race(lambda: send(app, phone, "YES"), lambda: send(worker, phone, "YES"))
    assert all(reply.status_code == 200 for reply in replies)
    assert sum(b"Order ID" in reply.data for reply in replies) == 1
    assert ledger(app, user) == (Decimal(90), 2, 1)


@pytest.mark.parametrize(
    "action, cash, shares, quantity, expected",
    [
        ("BUY", 50, 0, 8, (10, 8, 1)),
        ("SELL", 0, 10, 8, (32, 2, 1)),
        ("BUY", 100, 0, 8, (20, 16, 2)),
        ("SELL", 0, 8, 4, (32, 0, 2)),
    ],
)
def test_distinct_orders_reconcile_account(app, action, cash, shares, quantity, expected):
    phone, user = account(app, cash=cash, shares=shares)
    trading = app.extensions["trading"]

    def order():
        return trading.place_order(phone, "ECO", action, quantity)

    replies = race(order, order)
    assert sum(reply["ok"] for reply in replies) == expected[2]
    assert ledger(app, user) == expected


def test_receipt_write_failure_rolls_back_ledger_and_confirmation(app):
    phone, user = account(app)
    assert b"Please confirm" in send(app, phone, "buy 2 ECO").data
    sid = "SM" + uuid4().hex
    db = app.extensions["db"]
    with db.connection() as conn:
        conn.execute(
            f"ALTER TABLE dbo.ProcessedMessages ADD CONSTRAINT TestReceiptFailure CHECK (message_sid <> '{sid}')"
        )
        conn.commit()
    try:
        assert send(app, phone, "YES", sid).status_code == 503
        assert ledger(app, user) == (100, 0, 0)
    finally:
        with db.connection() as conn:
            conn.execute("ALTER TABLE dbo.ProcessedMessages DROP CONSTRAINT TestReceiptFailure")
            conn.commit()
    assert b"Order ID" in send(app, phone, "YES", sid).data
    assert ledger(app, user) == (90, 2, 1)


@pytest.mark.parametrize("end", ["cancel", "expire"])
def test_closed_intent_cannot_execute(app, end):
    phone, user = account(app)
    assert b"Please confirm" in send(app, phone, "buy 2 ECO").data
    if end == "cancel":
        assert b"Cancelled" in send(app, phone, "NO").data
    else:
        with app.extensions["db"].connection() as conn:
            conn.execute(
                "UPDATE dbo.BotSessions SET expires_at = DATEADD(second, -1, SYSUTCDATETIME()) WHERE phone_number = ?",
                phone,
            )
            conn.commit()
    assert b"nothing waiting" in send(app, phone, "YES").data
    assert ledger(app, user) == (100, 0, 0)


def test_migration_preserves_prior_receipts_and_ledger(app, sql_settings):
    phone, user = account(app)
    sid = "SM" + uuid4().hex
    assert app.extensions["trading"].place_order(phone, "ECO", "BUY", 2)["ok"]
    script = (DATABASE / "migrations" / "001_bot_sessions.sql").read_text()
    with app.extensions["db"].connection() as conn:
        conn.execute("DROP TABLE dbo.BotSessions")
        conn.execute(
            "INSERT INTO dbo.ProcessedMessages (message_sid, phone_number, response_text) VALUES (?, ?, ?)",
            sid, phone, "prior response",
        )
        conn.commit()
    with closing(pyodbc.connect(sql_settings.odbc_connection_string(), autocommit=True)) as conn:
        conn.timeout = 15
        run_sql_script(conn, script)
        run_sql_script(conn, script)
    assert b"prior response" in send(app, phone, "buy 2 ECO", sid).data
    assert ledger(app, user) == (90, 2, 1)
