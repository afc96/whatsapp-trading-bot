# Review a simulated order

A customer types `Buy Econet`, supplies the missing quantity, then changes their mind. What should happen to their balance? This walkthrough uses the seeded database and local text endpoint. It needs no Twilio or OpenAI credentials.

## Try a cancellation

Follow the [local setup](README.md#setup) with a disposable database and default confirmation settings. Pick the first synthetic phone identifier in the [Users seed](database/seed_data.sql). Keep it in the local simulator. In a second terminal, run the following Bash commands and paste that identifier at the prompt.

```bash
read -r -p "Seeded demo identifier: " DEMO_PHONE
send_demo_message() {
  curl -sS --fail http://127.0.0.1:5050/api/message \
    -H 'Content-Type: application/json' \
    -d "{\"phone\":\"${DEMO_PHONE:?}\",\"text\":\"$1\"}"
  printf '\n'
}
send_demo_message 'How much money do I have?'
send_demo_message 'Buy Econet'
send_demo_message '100'
send_demo_message 'NO'
send_demo_message 'How much money do I have?'
```

Use the fixed example messages above. The bot should ask for a quantity, show the proposed order and acknowledge cancellation. Compare the first and last balances. They should be identical.

## Confirm an order

```bash
send_demo_message 'Buy 100 Econet shares'
send_demo_message 'YES'
send_demo_message 'Show my last five transactions'
send_demo_message 'Show my portfolio'
```

With enough demo cash, the order should appear once in the recent transactions and the holding should increase by 100 shares. Prices come from the seed data. No exchange receives an order.

## Review a retry

Typing `YES` twice produces two messages. A webhook retry can deliver the *same* message twice. The [concurrent delivery test](tests/test_sql_server.py#L130-L145) sends the same identifier to two workers and again after a restart. Check the identical replies and the final ledger count. The [rollback test](tests/test_sql_server.py#L201-L218) covers an interrupted receipt write.

See [verification results](QA_REPORT.md) for the database requirements and remaining live-service checks.
