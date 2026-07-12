import httpx

from ffcopilot.api._http import DEFAULT_TIMEOUT, retry_request
from ffcopilot.api.auth import Tokens

_BASE_HEADERS = {"Accept": "application/json", "Content-Type": "application/json"}


class FFClient:
    def __init__(self, tokens: Tokens, base_url: str = "https://hippoverse.finanzfluss.de"):
        auth_headers = {
            "Authorization": f"Bearer {tokens.ff_access_token}",
            "WAPI-Authorization": f"Bearer {tokens.wapi_access_token}",
            **_BASE_HEADERS,
        }
        self._v1 = httpx.Client(base_url=f"{base_url}/api/v1", headers=auth_headers, timeout=DEFAULT_TIMEOUT)
        self._v3 = httpx.Client(base_url=f"{base_url}/api/v3", headers=auth_headers, timeout=DEFAULT_TIMEOUT)
        self._v4 = httpx.Client(base_url=f"{base_url}/api/v4", headers=auth_headers, timeout=DEFAULT_TIMEOUT)
        self._v5 = httpx.Client(base_url=f"{base_url}/api/v5", headers=auth_headers, timeout=DEFAULT_TIMEOUT)
        self._categories_cache: list[dict] | None = None

    def _get(self, client: httpx.Client, path: str, **kwargs) -> dict | list:
        r = retry_request(client.get, path, **kwargs)
        r.raise_for_status()
        return r.json()

    def _put(self, client: httpx.Client, path: str, json: dict, **kwargs) -> dict:
        r = retry_request(client.put, path, json=json, **kwargs)
        r.raise_for_status()
        return r.json()

    def _post(self, client: httpx.Client, path: str, json: dict, **kwargs) -> dict:
        r = retry_request(client.post, path, json=json, **kwargs)
        r.raise_for_status()
        return r.json()

    def get_v1(self, path: str, **kwargs): return self._get(self._v1, path, **kwargs)
    def get_v3(self, path: str, **kwargs): return self._get(self._v3, path, **kwargs)
    def get_v4(self, path: str, **kwargs): return self._get(self._v4, path, **kwargs)
    def get_v5(self, path: str, **kwargs): return self._get(self._v5, path, **kwargs)
    def put_v3(self, path: str, json: dict, **kwargs): return self._put(self._v3, path, json=json, **kwargs)
    def put_v4(self, path: str, json: dict, **kwargs): return self._put(self._v4, path, json=json, **kwargs)
    def post_v3(self, path: str, json: dict, **kwargs): return self._post(self._v3, path, json=json, **kwargs)

    def get_categories_cached(self) -> list[dict]:
        """Fetch categories once per client lifetime and cache in memory."""
        if self._categories_cache is None:
            self._categories_cache = self.get_v3("/categories")["categories"]
        return self._categories_cache

    def close(self):
        for c in (self._v1, self._v3, self._v4, self._v5):
            c.close()

    def __enter__(self): return self
    def __exit__(self, *args): self.close()
