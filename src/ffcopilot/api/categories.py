from ffcopilot.api.client import FFClient


def get_categories(client: FFClient) -> list[dict]:
    """All categories (root + subcategories). Each has slug, name, parentSlug."""
    return client.get_v3("/categories")["categories"]


def get_root_categories(client: FFClient) -> list[dict]:
    return [c for c in get_categories(client) if c.get("parentSlug") is None]


def get_subcategories(client: FFClient, parent_slug: str | None = None) -> list[dict]:
    cats = get_categories(client)
    subs = [c for c in cats if c.get("parentSlug") is not None]
    if parent_slug:
        subs = [c for c in subs if c["parentSlug"] == parent_slug]
    return subs


def create_category(client: FFClient, name: str, parent_slug: str | None = None) -> dict:
    return client.post_v3("/categories", json={"name": name, "parentSlug": parent_slug})
