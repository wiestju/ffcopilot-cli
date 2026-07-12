"""Unit tests for token caching (no API calls)."""

import json
import time
from unittest.mock import patch

import pytest

from ffcopilot.api.auth import Tokens

SAMPLE_TOKENS = Tokens(
    ff_access_token="header.payload.sig",
    wapi_access_token="header.payload.sig",
    refresh_token="header.refreshpayload.sig",
)


@pytest.fixture()
def tmp_cache_dir(tmp_path):
    with patch("ffcopilot.cache.CACHE_DIR", tmp_path), \
         patch("ffcopilot.cache.TOKENS_FILE", tmp_path / "tokens.json"):
        yield tmp_path


def test_load_tokens_missing_file(tmp_cache_dir):
    from ffcopilot.cache import load_tokens
    assert load_tokens() is None


def test_save_and_load_valid_tokens(tmp_cache_dir):
    from ffcopilot.cache import load_tokens, save_tokens
    save_tokens(SAMPLE_TOKENS)
    loaded = load_tokens()
    assert loaded is not None
    assert loaded.ff_access_token == SAMPLE_TOKENS.ff_access_token
    assert loaded.refresh_token == SAMPLE_TOKENS.refresh_token


def test_load_tokens_stale(tmp_cache_dir):
    """Tokens saved more than TOKEN_TTL seconds ago must not be returned."""
    from ffcopilot.cache import TOKEN_TTL, TOKENS_FILE, load_tokens, save_tokens
    save_tokens(SAMPLE_TOKENS)
    data = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))
    data["saved_at"] = time.time() - TOKEN_TTL - 60
    TOKENS_FILE.write_text(json.dumps(data), encoding="utf-8")
    assert load_tokens() is None


def test_load_refresh_token_returns_tuple(tmp_cache_dir):
    from ffcopilot.cache import load_refresh_token, save_tokens
    save_tokens(SAMPLE_TOKENS)
    result = load_refresh_token()
    assert result is not None
    rt, saved_at = result
    assert rt == SAMPLE_TOKENS.refresh_token
    assert saved_at > 0


def test_load_refresh_token_missing(tmp_cache_dir):
    from ffcopilot.cache import load_refresh_token
    assert load_refresh_token() is None


def test_clear_tokens(tmp_cache_dir):
    from ffcopilot.cache import clear_tokens, load_tokens, save_tokens
    save_tokens(SAMPLE_TOKENS)
    assert load_tokens() is not None
    clear_tokens()
    assert load_tokens() is None


def test_token_age_seconds_none_when_missing(tmp_cache_dir):
    from ffcopilot.cache import token_age_seconds
    assert token_age_seconds() is None


def test_token_age_seconds_after_save(tmp_cache_dir):
    from ffcopilot.cache import save_tokens, token_age_seconds
    save_tokens(SAMPLE_TOKENS)
    age = token_age_seconds()
    assert age is not None
    assert 0 <= age < 5  # saved just now
