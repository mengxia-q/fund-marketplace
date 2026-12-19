"""Real signed tokens against the support API: who can see the queue, a session and a customer's account."""
import time

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app.core.config import settings
from app.main import app

SECRET = "test-secret"


def token(sub, authorities=(), user_id=None, type_="access"):
    claims = {"sub": sub, "authorities": list(authorities), "type": type_, "exp": int(time.time()) + 600}
    if user_id is not None:
        claims["userId"] = user_id
    return jwt.encode(claims, SECRET, algorithm="HS256")


@pytest.fixture
def api(mock_db, mock_kafka, mock_manager, monkeypatch):
    monkeypatch.setattr(settings, "JWT_SECRET", SECRET)
    with TestClient(app) as c:
        yield c


def get(api, path, tok):
    return api.get(path, headers={"Authorization": f"Bearer {tok}"})


@pytest.mark.parametrize("authorities", [["ROLE_ADMIN"], ["ROLE_SUPPORT"], ["support:chat"]])
def test_support_staff_see_the_queue(api, authorities):
    assert get(api, "/api/support/queue", token("agent", authorities)).status_code == 200


@pytest.mark.parametrize("tok", [
    token("user1", ["user"], user_id=1),             # a customer
    token("pm", ["ROLE_PRODUCT_MANAGER", "fund:view"]),  # staff without support access
])
def test_others_cannot_see_the_queue(api, tok):
    assert get(api, "/api/support/queue", tok).status_code == 403


def test_refresh_tokens_are_rejected(api):
    assert get(api, "/api/support/queue", token("agent", ["ROLE_ADMIN"], type_="refresh")).status_code == 401


def test_customer_history_needs_a_customer_token(api, mock_db):
    assert api.get("/api/support/history/user/s1").status_code in (401, 403)  # no token
    assert get(api, "/api/support/history/user/s1", token("agent", ["ROLE_SUPPORT"])).status_code == 403


def test_customer_context_requires_serving_the_session(api, mock_db):
    mock_db.fetch_one.return_value = {"user_id": "1", "status": "HUMAN_SERVICING", "admin_id": "support2"}
    r = get(api, "/api/support/sessions/s1/customer", token("support1", ["ROLE_SUPPORT"]))
    assert r.status_code == 403


def test_customer_context_for_the_serving_agent(api, mock_db, mocker, monkeypatch):
    monkeypatch.setattr(settings, "ASSET_SERVICE_URL", "http://asset")
    monkeypatch.setattr(settings, "INTERNAL_SERVICE_TOKEN", "internal")
    mock_db.fetch_one.return_value = {"user_id": "1", "status": "HUMAN_SERVICING", "admin_id": "support1"}
    calls = []

    class FakeResponse:
        def raise_for_status(self): pass
        def json(self): return [{"fundCode": "000001", "currentValue": 10.0}]

    class FakeClient:
        def __init__(self, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): pass
        async def get(self, url, headers):
            calls.append((url, headers))
            return FakeResponse()

    mocker.patch("app.api.routes.httpx.AsyncClient", FakeClient)
    r = get(api, "/api/support/sessions/s1/customer", token("support1", ["ROLE_SUPPORT"]))
    assert r.status_code == 200 and r.json()["holdings"][0]["fundCode"] == "000001"
    assert calls == [("/internal/asset/holdings/1", {"X-Internal-Token": "internal"})]


def test_close_needs_staff_and_a_known_reason(api):
    staff = {"Authorization": f"Bearer {token('support1', ['ROLE_SUPPORT'])}"}
    assert api.post("/api/support/close", params={"session_id": "s1", "reason": "whatever"}, headers=staff).status_code == 400
    assert api.post("/api/support/close", params={"session_id": "s1", "reason": "resolved"},
                    headers={"Authorization": f"Bearer {token('7', user_id=7)}"}).status_code == 403
    assert api.post("/api/support/close", params={"session_id": "s1", "reason": "resolved"}, headers=staff).status_code == 200
