import time

import jwt
import pytest

from app.core.config import settings

SECRET = "test-secret-that-is-long-enough-for-hs256-signing"


@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", SECRET)
    monkeypatch.setattr(settings, "internal_service_token", "internal-test-token")


def make_token(sub="user1", user_id=1, authorities=("user",), token_type="access", exp_in=600, secret=SECRET):
    """Same claim shape as the Java JwtUtil."""
    claims = {"sub": sub, "authorities": list(authorities), "iat": int(time.time()), "exp": int(time.time()) + exp_in}
    if token_type:
        claims["type"] = token_type
    if user_id is not None:
        claims["userId"] = user_id
    return jwt.encode(claims, secret, algorithm="HS256")


def bearer(**kw):
    return {"Authorization": f"Bearer {make_token(**kw)}"}
