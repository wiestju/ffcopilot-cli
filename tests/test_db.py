"""Unit tests for the local SQLite transaction database."""

from unittest.mock import patch

import pytest

SAMPLE_TX = {
    "id": 1,
    "accountId": 10,
    "type": "withdrawal",
    "amount": -50.0,
    "bookingDate": "2026-06-15",
    "purpose": "Groceries",
    "counterpartName": "EDEKA",
    "counterpartAccountNumber": None,
    "isInterAccountTransfer": False,
}

INCOME_TX = {
    "id": 2,
    "accountId": 10,
    "type": "deposit",
    "amount": 1000.0,
    "bookingDate": "2026-06-01",
    "purpose": "Gehalt",
    "counterpartName": "Employer GmbH",
    "counterpartAccountNumber": None,
    "isInterAccountTransfer": False,
}

TRANSFER_TX = {
    "id": 3,
    "accountId": 10,
    "type": "withdrawal",
    "amount": -500.0,
    "bookingDate": "2026-06-10",
    "purpose": "Transfer",
    "counterpartName": "Broker GmbH",
    "counterpartAccountNumber": None,
    "isInterAccountTransfer": True,
}


@pytest.fixture(autouse=True)
def tmp_db(tmp_path):
    db_file = tmp_path / "test.db"
    with patch("ffcopilot.db.DB_FILE", db_file), \
         patch("ffcopilot.cache.DB_FILE", db_file):
        yield db_file


def test_upsert_and_count():
    from ffcopilot.db import transaction_count, upsert_transactions
    upsert_transactions([SAMPLE_TX], "FOOD_AND_BEVERAGES")
    assert transaction_count() == 1


def test_upsert_idempotent():
    from ffcopilot.db import transaction_count, upsert_transactions
    upsert_transactions([SAMPLE_TX], "FOOD_AND_BEVERAGES")
    upsert_transactions([SAMPLE_TX], "FOOD_AND_BEVERAGES")
    assert transaction_count() == 1  # no duplicate


def test_query_report_income_and_expenses():
    from ffcopilot.db import query_report, upsert_transactions
    upsert_transactions([SAMPLE_TX], "FOOD_AND_BEVERAGES")
    upsert_transactions([INCOME_TX], "SALARY")
    result = query_report("2026-06-01", "2026-06-30")
    assert result["income"] == 1000.0
    assert result["expenses"] == -50.0
    assert result["net"] == 950.0


def test_query_report_excludes_transfers():
    from ffcopilot.db import query_report, upsert_transactions
    upsert_transactions([TRANSFER_TX], "ACCOUNT_TRANSFER")
    result = query_report("2026-06-01", "2026-06-30")
    assert result["expenses"] == 0.0   # transfer excluded


def test_query_budget_by_category():
    from ffcopilot.db import query_budget, upsert_transactions
    upsert_transactions([SAMPLE_TX], "FOOD_AND_BEVERAGES")
    upsert_transactions([INCOME_TX], "SALARY")
    result = query_budget("2026-06-01", "2026-06-30")
    slugs = {r["slug"] for r in result}
    assert "FOOD_AND_BEVERAGES" in slugs
    assert "SALARY" in slugs


def test_query_budget_excludes_account_transfer():
    from ffcopilot.db import query_budget, upsert_transactions
    upsert_transactions([TRANSFER_TX], "ACCOUNT_TRANSFER")
    result = query_budget("2026-06-01", "2026-06-30")
    assert all(r["slug"] != "ACCOUNT_TRANSFER" for r in result)


def test_meta_get_set():
    from ffcopilot.db import get_meta, set_meta
    set_meta("test_key", "test_value")
    assert get_meta("test_key") == "test_value"


def test_last_sync_initially_none():
    from ffcopilot.db import last_sync
    assert last_sync() is None


def test_summarize_by_category_tree():
    from ffcopilot.db import summarize

    parents = {
        "INCOME": None, "SALARY": "INCOME", "285216_extra_1": "INCOME",
        "SAVING_AND_INVESTING": None, "SECURITIES_INVESTMENT": "SAVING_AND_INVESTING",
        "LEISURE": None, "RESTAURANT_CAFE_BAR": "LEISURE",
    }
    rows = [
        (1000.0, "SALARY"),
        (200.0, "285216_extra_1"),           # custom income category
        (-100.0, "RESTAURANT_CAFE_BAR"),
        (30.0, "RESTAURANT_CAFE_BAR"),       # friend pays back: lowers spending
        (-500.0, "SECURITIES_INVESTMENT"),   # put aside, not spending
        (-20.0, None),                       # uncategorized: by sign
    ]
    r = summarize(rows, parents)
    assert r["income"] == 1200.0
    assert r["expenses"] == -90.0
    assert r["net"] == 1110.0
    assert r["saved"] == 500.0
    assert r["cash_flow"] == 610.0
    assert r["savings_rate"] == 92.5
