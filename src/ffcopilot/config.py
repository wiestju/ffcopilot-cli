from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ff_email: str
    ff_password: str
    ff_base_url: str = "https://hippoverse.finanzfluss.de"

    model_config = {"env_file": ".env"}


@lru_cache
def get_settings() -> Settings:
    """Load settings on first use, not at import time.

    Deferring this means `ffcopilot --help`/`--version` (and CLI startup in
    general) works even before `.env` exists — only commands that actually
    talk to the API need credentials.
    """
    return Settings()
