import os

import httpx
import pytest
from dotenv import load_dotenv

from ffcopilot.api.auth import Tokens, login, refresh

load_dotenv()

pytestmark = pytest.mark.integration


def test_login_returns_tokens():
    tokens = login(os.environ["FF_EMAIL"], os.environ["FF_PASSWORD"])
    assert isinstance(tokens, Tokens)
    assert tokens.ff_access_token
    assert tokens.wapi_access_token
    assert tokens.refresh_token


def test_login_wrong_password_raises():
    with pytest.raises(httpx.HTTPStatusError):
        login(os.environ["FF_EMAIL"], "wrong_password_123!")


def test_refresh_token(tokens: "Tokens"):
    new_tokens = refresh(tokens.refresh_token)
    assert isinstance(new_tokens, Tokens)
    assert new_tokens.ff_access_token
    assert new_tokens.wapi_access_token
    assert new_tokens.refresh_token
