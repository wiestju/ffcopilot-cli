"""CLI command tests using Typer's test runner (no real API calls)."""

import json
from contextlib import contextmanager
from unittest.mock import ANY, MagicMock, patch

import pytest
from typer.testing import CliRunner

from ffcopilot.cli.main import app

runner = CliRunner()

MOCK_ACCOUNTS = [
    {"id": 1, "name": "Giro", "bankName": "Example Bank", "balance": 1234.56,
     "currency": "EUR", "type": "02_cash"}
]

MOCK_TRANSACTIONS = {
    "transactions": [
        {"id": 111, "amount": -45.0, "bookingDate": "2026-06-01",
         "counterpartName": "EDEKA", "purpose": "Lebensmittel",
         "counterpartAccountNumber": None, "isInterAccountTransfer": False}
    ],
    "paging": {"page": 1, "perPage": 50, "totalItemCount": 1, "pageCount": 1},
    "meta": {},
}

MOCK_CATEGORIES = [
    {"slug": "FOOD_AND_GROCERIES", "name": "Lebensmittel", "parentSlug": None},
    {"slug": "SALARY", "name": "Gehalt", "parentSlug": None},
]


@contextmanager
def _mock_client(accounts=None, txns=None, cats=None):
    """Patch all API calls in the CLI module's namespace."""
    client = MagicMock()
    client.__enter__ = MagicMock(return_value=client)
    client.__exit__ = MagicMock(return_value=False)

    _cats = cats or MOCK_CATEGORIES
    _txns = txns or MOCK_TRANSACTIONS
    _accs = accounts or MOCK_ACCOUNTS
    _roots = [c for c in _cats if c["parentSlug"] is None]

    # Patch in the CLI module's own namespace (where the names were imported to)
    with patch("ffcopilot.cli.main._client", return_value=client), \
         patch("ffcopilot.cli.main.get_accounts", return_value=_accs), \
         patch("ffcopilot.cli.main.get_transactions", return_value=_txns), \
         patch("ffcopilot.cli.main.get_transaction", return_value=_txns["transactions"][0]), \
         patch("ffcopilot.cli.main.get_unlabeled", return_value=_txns), \
         patch("ffcopilot.cli.main.get_by_category", return_value=_txns), \
         patch("ffcopilot.cli.main.get_categories", return_value=_cats), \
         patch("ffcopilot.cli.main.get_root_categories", return_value=_roots), \
         patch("ffcopilot.cli.main.get_subcategories", return_value=[]):
        yield client


@pytest.fixture()
def mock_client():
    with _mock_client() as c:
        yield c


# ---------------------------------------------------------------------------
# accounts
# ---------------------------------------------------------------------------

def test_accounts_command():
    with _mock_client():
        result = runner.invoke(app, ["accounts"])
    assert result.exit_code == 0
    assert "Giro" in result.output
    assert "1234" in result.output


def test_accounts_json():
    with _mock_client():
        result = runner.invoke(app, ["accounts", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert isinstance(data, list)
    assert data[0]["name"] == "Giro"


# ---------------------------------------------------------------------------
# transactions
# ---------------------------------------------------------------------------

def test_transactions_command():
    with _mock_client():
        result = runner.invoke(app, ["transactions"])
    assert result.exit_code == 0
    assert "EDEKA" in result.output


def test_transactions_json():
    with _mock_client():
        result = runner.invoke(app, ["transactions", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert isinstance(data, list)
    assert data[0]["id"] == 111


def test_transactions_income_filter():
    txns_with_income = {
        **MOCK_TRANSACTIONS,
        "transactions": [
            {"id": 222, "amount": 1000.0, "bookingDate": "2026-06-01",
             "counterpartName": "Employer", "purpose": "Gehalt",
             "isInterAccountTransfer": False},
            {"id": 111, "amount": -45.0, "bookingDate": "2026-06-01",
             "counterpartName": "EDEKA", "purpose": "Lebensmittel",
             "isInterAccountTransfer": False},
        ],
    }
    with _mock_client(txns=txns_with_income):
        result = runner.invoke(app, ["transactions", "--income", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert all(t["amount"] > 0 for t in data)


# ---------------------------------------------------------------------------
# categories
# ---------------------------------------------------------------------------

def test_categories_command():
    with _mock_client():
        result = runner.invoke(app, ["categories"])
    assert result.exit_code == 0
    assert "FOOD_AND_GROCERIES" in result.output


def test_categories_json():
    with _mock_client():
        result = runner.invoke(app, ["categories", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert any(c["slug"] == "FOOD_AND_GROCERIES" for c in data)


# ---------------------------------------------------------------------------
# label
# ---------------------------------------------------------------------------

def test_label_command():
    from ffcopilot.cli import main as cli_mod
    with _mock_client():
        with patch.object(cli_mod, "bulk_label", return_value={"updatedCount": 1}) as mock_label:
            result = runner.invoke(app, ["label", "111", "--category", "FOOD_AND_GROCERIES"])
            mock_label.assert_called_once_with(ANY, [111], "FOOD_AND_GROCERIES")
    assert result.exit_code == 0
    assert "Labeled" in result.output


# ---------------------------------------------------------------------------
# mark-transfer
# ---------------------------------------------------------------------------

def test_mark_transfer_command():
    from ffcopilot.cli import main as cli_mod
    with _mock_client():
        with patch.object(cli_mod, "mark_as_transfer", return_value={}) as mock_mt:
            result = runner.invoke(app, ["mark-transfer", "111", "222"])
            mock_mt.assert_called_once_with(ANY, [111, 222], is_transfer=True)
    assert result.exit_code == 0
    assert "Marked" in result.output


# ---------------------------------------------------------------------------
# unlabeled
# ---------------------------------------------------------------------------

def test_unlabeled_command():
    with _mock_client():
        result = runner.invoke(app, ["unlabeled"])
    assert result.exit_code == 0


# ---------------------------------------------------------------------------
# report (offline)
# ---------------------------------------------------------------------------

def test_report_offline(tmp_path):
    from ffcopilot.db import upsert_transactions

    with patch("ffcopilot.db.DB_FILE", tmp_path / "db.db"), \
         patch("ffcopilot.cache.DB_FILE", tmp_path / "db.db"):
        upsert_transactions(
            [{"id": 1, "accountId": 1, "type": "deposit", "amount": 1000.0,
              "bookingDate": "2026-06-01", "purpose": "Gehalt",
              "counterpartName": "Employer", "counterpartAccountNumber": None,
              "isInterAccountTransfer": False}],
            "SALARY",
        )
        upsert_transactions(
            [{"id": 2, "accountId": 1, "type": "withdrawal", "amount": -200.0,
              "bookingDate": "2026-06-15", "purpose": "Shop",
              "counterpartName": "Store", "counterpartAccountNumber": None,
              "isInterAccountTransfer": False}],
            "FOOD_AND_GROCERIES",
        )
        with _mock_client():
            result = runner.invoke(app, ["report", "--month", "2026-06", "--offline", "--json"])

    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["income"] == 1000.0
    assert data["expenses"] == -200.0
    assert data["net"] == 800.0
