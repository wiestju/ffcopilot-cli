import os

import pytest
from dotenv import load_dotenv

from ffcopilot.api.auth import Tokens, get_tokens
from ffcopilot.api.client import FFClient

load_dotenv()


@pytest.fixture(autouse=True)
def _isolated_db(tmp_path, monkeypatch):
    """Never let a test read or write the real ~/.ffcopilot/data.db."""
    db_file = tmp_path / "isolated.db"
    monkeypatch.setattr("ffcopilot.db.DB_FILE", db_file)
    monkeypatch.setattr("ffcopilot.cache.DB_FILE", db_file)


@pytest.fixture(scope="session")
def tokens() -> Tokens:
    email = os.environ["FF_EMAIL"]
    password = os.environ["FF_PASSWORD"]
    base_url = os.environ.get("FF_BASE_URL", "https://hippoverse.finanzfluss.de")
    return get_tokens(email, password, base_url)


@pytest.fixture(scope="session")
def client(tokens: Tokens) -> FFClient:
    base_url = os.environ.get("FF_BASE_URL", "https://hippoverse.finanzfluss.de")
    c = FFClient(tokens, base_url)
    yield c
    c.close()
