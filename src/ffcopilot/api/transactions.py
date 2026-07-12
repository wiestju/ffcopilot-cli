from ffcopilot.api.client import FFClient


def get_transactions(client: FFClient, **params) -> dict:
    """Returns {"transactions": [...], "paging": {...}, "meta": {...}}."""
    return client.get_v5("/transactions", params=params)


def get_transaction(client: FFClient, transaction_id: int | str) -> dict:
    return client.get_v4(f"/transactions/{transaction_id}")


def get_unlabeled(client: FFClient, **params) -> dict:
    return get_transactions(client, isUnlabeled="true", **params)


def get_by_category(client: FFClient, category_slug: str, **params) -> dict:
    return get_transactions(client, **{"category[]": category_slug, **params})


def bulk_label(client: FFClient, transaction_ids: list[int], category_slug: str) -> dict:
    """Assign a category to multiple transactions at once."""
    return client.put_v4(
        "/transactions/bulkUpdate",
        json={"transactionIds": transaction_ids, "categorySlug": category_slug},
    )


def mark_as_transfer(client: FFClient, transaction_ids: list[int], is_transfer: bool = True) -> dict:
    """Set the isInterAccountTransfer flag to exclude transactions from budget statistics."""
    return client.put_v4(
        "/transactions/bulkUpdate",
        json={"transactionIds": transaction_ids, "isInterAccountTransfer": is_transfer},
    )
