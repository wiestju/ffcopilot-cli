from ffcopilot.api.investments import market_value_by_account


def test_market_value_by_account_sums_positions():
    invs = [
        {"accountId": 1, "currentMarketValueAC": 100.0},
        {"accountId": 1, "currentMarketValueAC": 50.5},
        {"accountId": 2, "currentMarketValueAC": None},
        {"accountId": None, "currentMarketValueAC": 999.0},
    ]
    assert market_value_by_account(invs) == {1: 150.5, 2: 0.0}
