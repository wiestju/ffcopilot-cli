from dataclasses import dataclass

import httpx

from ffcopilot.api._http import DEFAULT_TIMEOUT, retry_request


@dataclass
class Tokens:
    ff_access_token: str
    wapi_access_token: str
    refresh_token: str


def login(email: str, password: str, base_url: str = "https://hippoverse.finanzfluss.de") -> Tokens:
    r = retry_request(
        httpx.post,
        f"{base_url}/api/v3/auth/login",
        json={"email": email, "password": password},
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        timeout=DEFAULT_TIMEOUT,
    )
    r.raise_for_status()
    data = r.json()
    return Tokens(
        ff_access_token=data["ffAccessToken"],
        wapi_access_token=data["wapiAccessToken"],
        refresh_token=data["refreshToken"],
    )


def refresh(refresh_token: str, base_url: str = "https://hippoverse.finanzfluss.de") -> Tokens:
    r = retry_request(
        httpx.post,
        f"{base_url}/api/v2/auth/refreshAuth",
        json={"refresh_token": refresh_token},
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        timeout=DEFAULT_TIMEOUT,
    )
    r.raise_for_status()
    data = r.json()
    return Tokens(
        ff_access_token=data["ffAccessToken"],
        wapi_access_token=data["wapiAccessToken"],
        refresh_token=data["refreshToken"],
    )


def get_tokens(email: str, password: str, base_url: str = "https://hippoverse.finanzfluss.de") -> Tokens:
    """Return valid tokens: from cache → refresh → fresh login (in that order)."""
    from ffcopilot.cache import load_refresh_token, load_tokens, save_tokens

    cached = load_tokens()
    if cached:
        return cached

    result = load_refresh_token()
    if result:
        rt, _ = result
        try:
            tokens = refresh(rt, base_url)
            save_tokens(tokens)
            return tokens
        except Exception:
            pass

    tokens = login(email, password, base_url)
    save_tokens(tokens)
    return tokens
