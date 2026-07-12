from functools import lru_cache

from pydantic_settings import BaseSettings

from ffcopilot.cache import CACHE_DIR

GLOBAL_ENV_FILE = CACHE_DIR / ".env"


class Settings(BaseSettings):
    ff_email: str
    ff_password: str
    ff_base_url: str = "https://hippoverse.finanzfluss.de"

    # Global config (written by `ffcopilot init`) is read first; a repo-local
    # .env — used by contributors running from a checkout — overrides it.
    model_config = {"env_file": [str(GLOBAL_ENV_FILE), ".env"]}


@lru_cache
def get_settings() -> Settings:
    """Load settings on first use, not at import time.

    Deferring this means `ffcopilot --help`/`--version` (and CLI startup in
    general) works even before `.env` exists — only commands that actually
    talk to the API need credentials.
    """
    return Settings()
