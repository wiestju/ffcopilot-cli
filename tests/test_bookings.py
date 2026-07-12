"""Integration tests for the transactions API."""

import pytest

from ffcopilot.api.categories import get_root_categories
from ffcopilot.api.client import FFClient
from ffcopilot.api.transactions import (
    get_by_category,
    get_transaction,
    get_transactions,
    get_unlabeled,
)

pytestmark = pytest.mark.integration


def test_get_transactions_returns_data(client: FFClient):
    result = get_transactions(client, perPage=10)
    assert "transactions" in result
    assert "paging" in result
    assert "meta" in result
    assert len(result["transactions"]) > 0


def test_transaction_has_required_fields(client: FFClient):
    result = get_transactions(client, perPage=1)
    txn = result["transactions"][0]
    for field in ("id", "amount", "bookingDate", "counterpartName"):
        assert field in txn


def test_get_single_transaction(client: FFClient):
    result = get_transactions(client, perPage=1)
    txn_id = result["transactions"][0]["id"]
    txn = get_transaction(client, txn_id)
    assert txn["id"] == txn_id


def test_get_unlabeled_transactions(client: FFClient):
    result = get_unlabeled(client, perPage=5)
    assert "transactions" in result


def test_get_by_category_returns_transactions(client: FFClient):
    cats = get_root_categories(client)
    if cats:
        result = get_by_category(client, cats[0]["slug"], perPage=5)
        assert "transactions" in result


def test_paging_info(client: FFClient):
    result = get_transactions(client, perPage=1)
    paging = result["paging"]
    for field in ("page", "perPage", "totalItemCount"):
        assert field in paging
