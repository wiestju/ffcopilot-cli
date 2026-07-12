import pytest

from ffcopilot.api.accounts import get_account, get_accounts
from ffcopilot.api.client import FFClient

pytestmark = pytest.mark.integration


def test_get_accounts_returns_list(client: FFClient):
    accounts = get_accounts(client)
    assert isinstance(accounts, list)
    assert len(accounts) > 0


def test_account_has_required_fields(client: FFClient):
    accounts = get_accounts(client)
    first = accounts[0]
    assert "id" in first
    assert "name" in first
    assert "balance" in first
    assert "currency" in first


def test_get_single_account(client: FFClient):
    accounts = get_accounts(client)
    account_id = accounts[0]["id"]
    account = get_account(client, account_id)
    assert "name" in account
    assert "balance" in account
