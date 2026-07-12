import pytest

from ffcopilot.api.categories import get_categories, get_root_categories, get_subcategories
from ffcopilot.api.client import FFClient

pytestmark = pytest.mark.integration


def test_get_categories_returns_list(client: FFClient):
    categories = get_categories(client)
    assert isinstance(categories, list)
    assert len(categories) > 0


def test_category_has_required_fields(client: FFClient):
    categories = get_categories(client)
    for cat in categories:
        assert "slug" in cat
        assert "name" in cat


def test_root_categories_have_no_parent(client: FFClient):
    roots = get_root_categories(client)
    assert len(roots) > 0
    assert all(c["parentSlug"] is None for c in roots)


def test_subcategories_have_parent(client: FFClient):
    subcats = get_subcategories(client)
    assert all(c["parentSlug"] is not None for c in subcats)


def test_subcategories_filter_by_parent(client: FFClient):
    roots = get_root_categories(client)
    if roots:
        parent_slug = roots[0]["slug"]
        children = get_subcategories(client, parent_slug=parent_slug)
        assert all(c["parentSlug"] == parent_slug for c in children)
