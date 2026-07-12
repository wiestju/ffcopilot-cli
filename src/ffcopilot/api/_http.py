"""Shared HTTP helpers: default timeout and retry-with-backoff, used by both
the auth requests (login/refresh) and the authenticated API client."""

import time

import httpx

DEFAULT_TIMEOUT = httpx.Timeout(30.0)

_RETRY_STATUSES = {429, 503}
_MAX_RETRIES = 3


def retry_request(fn, *args, **kwargs):
    """Call fn(*args, **kwargs), retrying on 429/503 with exponential backoff."""
    for attempt in range(_MAX_RETRIES):
        response = fn(*args, **kwargs)
        if response.status_code not in _RETRY_STATUSES or attempt == _MAX_RETRIES - 1:
            return response
        time.sleep(2 ** attempt)
    return response  # unreachable but satisfies type checkers
