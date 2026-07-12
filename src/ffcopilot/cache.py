"""Token caching and cache-directory constants.

The Finanzfluss API JWTs carry no `exp` claim, so we track freshness with a
local timestamp.  Access tokens are considered valid for TOKEN_TTL seconds;
after that we try the refresh token before falling back to a full login.
"""

import json
import os
import stat
import time
from dataclasses import asdict
from pathlib import Path

from ffcopilot.api.auth import Tokens

CACHE_DIR = Path.home() / ".ffcopilot"
TOKENS_FILE = CACHE_DIR / "tokens.json"
DB_FILE = CACHE_DIR / "data.db"

TOKEN_TTL = 55 * 60        # 55 minutes — refresh before the typical 1-hour server expiry
REFRESH_TTL = 30 * 24 * 3600  # 30 days for the refresh token


def load_tokens() -> Tokens | None:
    """Return cached tokens if they are still within TOKEN_TTL."""
    if not TOKENS_FILE.exists():
        return None
    try:
        data = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))
        age = time.time() - data.get("saved_at", 0)
        if age < TOKEN_TTL:
            return Tokens(
                ff_access_token=data["ff_access_token"],
                wapi_access_token=data["wapi_access_token"],
                refresh_token=data["refresh_token"],
            )
    except Exception:
        pass
    return None


def load_refresh_token() -> tuple[str, float] | None:
    """Return (refresh_token, saved_at) if the refresh token is still usable."""
    if not TOKENS_FILE.exists():
        return None
    try:
        data = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))
        saved_at = data.get("saved_at", 0)
        if time.time() - saved_at < REFRESH_TTL:
            return data["refresh_token"], saved_at
    except Exception:
        pass
    return None


def save_tokens(tokens: Tokens) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    payload = asdict(tokens)
    payload["saved_at"] = time.time()
    TOKENS_FILE.write_text(json.dumps(payload), encoding="utf-8")
    # Bearer tokens in plaintext — restrict to owner-only (no-op on Windows beyond read-only toggle).
    os.chmod(TOKENS_FILE, stat.S_IRUSR | stat.S_IWUSR)


def clear_tokens() -> None:
    if TOKENS_FILE.exists():
        TOKENS_FILE.unlink()


def token_age_seconds() -> float | None:
    """Return how many seconds ago the cached token was saved, or None if no cache."""
    if not TOKENS_FILE.exists():
        return None
    try:
        data = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))
        return time.time() - data.get("saved_at", 0)
    except Exception:
        return None
