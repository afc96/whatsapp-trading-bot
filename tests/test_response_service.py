from services.response_service import ResponseService


def test_all_prices_lists_every_available_instrument():
    rows = [
        {
            "symbol": f"SYM{index}",
            "last_price": 1.0,
            "change_pct": 0,
            "currency": "USD",
        }
        for index in range(16)
    ]

    message = ResponseService().all_prices(rows)

    assert "SYM0" in message
    assert "SYM15" in message
    assert message.count("•") == 16
