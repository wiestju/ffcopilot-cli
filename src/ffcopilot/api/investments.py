from ffcopilot.api.client import FFClient


def get_investments(client: FFClient) -> list[dict]:
    """All positions (securities, crypto, precious metals, manual assets) with
    live market values. This is what the web dashboard uses for depot values;
    /accounts reports 0 for depot and material-asset accounts."""
    items: list[dict] = []
    page = 1
    while True:
        data = client.get_v1("/investments", params={"perPage": 200, "page": page})
        items.extend(data.get("investments", []))
        paging = data.get("paging", {})
        if page >= paging.get("pageCount", 1):
            return items
        page += 1


def market_value_by_account(investments: list[dict]) -> dict[int, float]:
    totals: dict[int, float] = {}
    for inv in investments:
        acc = inv.get("accountId")
        if acc is not None:
            totals[acc] = totals.get(acc, 0.0) + (inv.get("currentMarketValueAC") or 0.0)
    return totals
