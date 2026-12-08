# Demo Script

Use seeded phone number `+263771000001`.

## 1. Greeting/help

Message:

`Hi`

Expected: Bot lists examples and supported actions.

## 2. Price check

Message:

`How much is CBZ trading at?`

Expected: Bot returns CBZ last price, bid/ask, and change percentage.

## 3. Portfolio

Message:

`Show my portfolio`

Expected: Bot returns holdings in ECO, DLTA, CBZ and total portfolio value.

## 4. Account balance

Message:

`How much money do I have?`

Expected: Bot returns available cash balance.

## 5. Buy order with confirmation

Message:

`Buy 100 Econet shares`

Expected: Bot previews the order and asks for `YES` or `NO`.

Then send:

`YES`

Expected: Bot places/executes the order, returns order ID and new balance.

## 6. Sell validation

Message:

`Sell my 30 Delta shares`

Expected: Bot previews sell order and asks for confirmation.

Send:

`YES`

Expected: Bot executes the sell and updates balance/holdings.

## 7. Transaction history

Message:

`Show my last five transactions`

Expected: Bot returns a readable list of recent orders.

## 8. Partial command clarification

Message:

`Buy Econet`

Expected: Bot asks for quantity.

Reply:

`100`

Expected: Bot completes the command and asks for confirmation.

## 9. Voice note

Send a WhatsApp voice note saying:

`How much money do I have?`

Expected: Bot replies with `I heard: ...` and then returns account balance.

## 10. Starter compatibility check

Message:

`show me the price of ZANACO`

Expected: Bot returns the seeded ZANACO price.

Message:

`I want to buy 200 shares of ZSUG`

Expected: Bot previews a ZSUG buy order and asks for confirmation.

## Backup demo without WhatsApp

Use the opt-in loopback demo listener and its `/api/message` route if Twilio or ngrok fails. [Local setup](README.md#setup)
