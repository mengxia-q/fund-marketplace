"""Route-level identity checks, without a database or an LLM."""
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import history_routes, query_routes, session_routes, user_routes
from app.core.deps import get_agent, get_db_pool
from app.core.vector_store import safe_document_name
from app.services.user_session_service import SessionOwnershipError, UserSession
from tests.security._support import bearer, jwt_secret  # noqa: F401 (autouse fixture)


@pytest.fixture
def client(monkeypatch):
    app = FastAPI()
    for r in (query_routes.router, history_routes.router, user_routes.router, session_routes.router):
        app.include_router(r, prefix="/api/v1")
    app.state.db_pool = object()
    app.dependency_overrides[get_agent] = lambda: object()
    app.dependency_overrides[get_db_pool] = lambda: object()
    monkeypatch.setattr(query_routes, "save_message", AsyncMock())
    monkeypatch.setattr(query_routes, "update_session_title", AsyncMock())
    return TestClient(app)


@pytest.mark.parametrize("method,path", [
    ("get", "/api/v1/chat/stream?query=hi&user_id=2"),
    ("post", "/api/v1/chat/invoke"),
    ("get", "/api/v1/conversations/s1"),
    ("get", "/api/v1/users/2/sessions"),
    ("put", "/api/v1/sessions/s1/title"),
    ("delete", "/api/v1/sessions/s1"),
])
def test_no_token_is_rejected(client, method, path):
    assert getattr(client, method)(path).status_code == 401


def test_spoofed_header_and_param_are_ignored(client, monkeypatch):
    """The G2 bypass: X-User-Id header and user_id parameter used to choose the user."""
    seen = {}

    async def fake_create(db_pool, user_id, session_id, title=None):
        seen["session_user"] = user_id
        return UserSession(1, user_id, session_id, "t", None, None)

    async def fake_stream(agent, query, session_id, user_id=None):
        seen["agent_user"] = user_id
        yield "event: end\ndata: {}\n\n"

    monkeypatch.setattr(query_routes, "create_user_session", fake_create)
    monkeypatch.setattr(query_routes.agent_service, "astream_agent_events", fake_stream)
    headers = {**bearer(user_id=1), "X-User-Id": "2"}
    r = client.get("/api/v1/chat/stream", params={"query": "hi", "user_id": "2"}, headers=headers)
    assert r.status_code == 200
    assert seen == {"session_user": "1", "agent_user": "1"}


def test_someone_elses_session_is_not_found(client, monkeypatch):
    async def owned_by_other(db_pool, user_id, session_id, title=None):
        raise SessionOwnershipError(session_id)

    monkeypatch.setattr(query_routes, "create_user_session", owned_by_other)
    r = client.get("/api/v1/chat/stream", params={"query": "hi", "session_id": "victim"}, headers=bearer(user_id=1))
    assert r.status_code == 404


def test_admin_token_cannot_chat(client):
    r = client.get("/api/v1/chat/stream", params={"query": "hi"}, headers=bearer(sub="admin", user_id=None,
                                                                                   authorities=("rag:upload",)))
    assert r.status_code == 403


def test_cannot_list_another_users_sessions(client):
    assert client.get("/api/v1/users/2/sessions", headers=bearer(user_id=1)).status_code == 403


@pytest.mark.parametrize("name", ["../app/main.py", "/etc/passwd", "a/b.pdf", ".env", "..", "", "x\\y.pdf"])
def test_unsafe_document_names_are_rejected(name):
    with pytest.raises(ValueError):
        safe_document_name(name)


def test_plain_document_name_is_accepted():
    assert safe_document_name("fund_000001_factsheet.pdf") == "fund_000001_factsheet.pdf"
