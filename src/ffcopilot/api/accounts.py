from ffcopilot.api.client import FFClient


def get_accounts(client: FFClient) -> list[dict]:
    return client.get_v4("/accounts")["accounts"]


def get_account(client: FFClient, account_id: str | int) -> dict:
    return client.get_v4(f"/accounts/{account_id}")
