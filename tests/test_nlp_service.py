from services.nlp_service import (
    ACCOUNT_BALANCE,
    BUY_STOCK,
    MARKET_PRICES,
    SELL_STOCK,
    STOCK_PRICE,
    TRANSACTION_HISTORY,
    VIEW_PORTFOLIO,
    NlpService,
)


def test_buy_econet_variations():
    nlp = NlpService()
    examples = [
        "Buy 100 Econet shares",
        "I want to purchase 100 shares of Econet Wireless",
        "get me 100 ECO",
        "place a buy order for 100 econet",
    ]
    for text in examples:
        parsed = nlp.parse(text)
        assert parsed.intent == BUY_STOCK
        assert parsed.symbol == "ECO"
        assert parsed.quantity == 100


def test_sell_delta_variations():
    nlp = NlpService()
    examples = [
        "Sell my 30 Delta shares",
        "offload 30 dlta",
        "dispose 30 shares of delta corporation",
    ]
    for text in examples:
        parsed = nlp.parse(text)
        assert parsed.intent == SELL_STOCK
        assert parsed.symbol == "DLTA"
        assert parsed.quantity == 30


def test_informational_intents():
    nlp = NlpService()
    assert nlp.parse("show my portfolio").intent == VIEW_PORTFOLIO
    assert nlp.parse("what stocks do I own?").intent == VIEW_PORTFOLIO
    assert nlp.parse("show my last five transactions").intent == TRANSACTION_HISTORY
    assert nlp.parse("what did I buy this week?").date_range == "this_week"
    assert nlp.parse("what did I sell last week?").date_range == "last_week"
    assert nlp.parse("show my orders last month").date_range == "last_month"
    assert nlp.parse("how much money do I have?").intent == ACCOUNT_BALANCE
    assert nlp.parse("market today").intent == MARKET_PRICES


def test_price_lookup():
    nlp = NlpService()
    parsed = nlp.parse("How much is CBZ trading at?")
    assert parsed.intent == STOCK_PRICE
    assert parsed.symbol == "CBZ"

    parsed = nlp.parse("show me the price of ZANACO")
    assert parsed.intent == STOCK_PRICE
    assert parsed.symbol == "ZANACO"


def test_starter_instrument_variations():
    nlp = NlpService()
    parsed = nlp.parse("I want to buy 200 shares of ZSUG")
    assert parsed.intent == BUY_STOCK
    assert parsed.symbol == "ZSUG"
    assert parsed.quantity == 200

    parsed = nlp.parse("offload my 50 BATA shares")
    assert parsed.intent == SELL_STOCK
    assert parsed.symbol == "BATA"
    assert parsed.quantity == 50


def test_missing_fields():
    nlp = NlpService()
    parsed = nlp.parse("buy econet")
    assert parsed.intent == BUY_STOCK
    assert parsed.symbol == "ECO"
    assert parsed.missing_fields == ["quantity"]

    parsed = nlp.parse("price please")
    assert parsed.intent == STOCK_PRICE
    assert parsed.missing_fields == ["symbol"]
