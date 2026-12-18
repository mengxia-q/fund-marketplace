import pytest
from fastapi import HTTPException

from app.core.auth import decode_access_token
from app.core.config import settings
from tests.security._support import jwt_secret, make_token  # noqa: F401 (autouse fixture)


def test_valid_user_token():
    p = decode_access_token(make_token(user_id=7))
    assert p.user_id == "7" and p.username == "user1" and "user" in p.authorities


def test_legacy_token_without_type_is_accepted_as_access():
    assert decode_access_token(make_token(token_type=None)).user_id == "1"


@pytest.mark.parametrize("token", [
    make_token(token_type="refresh"),          # refresh token used as access token
    make_token(exp_in=-10),                    # expired
    make_token(secret="some-other-secret-that-is-also-long-enough"),  # forged
    "not-a-jwt",
])
def test_rejected_tokens(token):
    with pytest.raises(HTTPException) as e:
        decode_access_token(token)
    assert e.value.status_code == 401


def test_unconfigured_secret_fails_closed(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", "")
    with pytest.raises(HTTPException) as e:
        decode_access_token(make_token())
    assert e.value.status_code == 401
