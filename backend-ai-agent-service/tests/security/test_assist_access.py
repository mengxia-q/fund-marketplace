"""Only support staff can ask for agent assist, and only for sessions that reached support."""
import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.core.auth import Principal, get_principal
from app.core.deps import get_db_pool, get_llm
from app.main import app
from app.services import assist_store


class _Cursor:
    def __init__(self, session_exists):
        self.session_exists, self.last = session_exists, ""
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    async def execute(self, sql, params=None): self.last = sql
    async def fetchone(self): return (1,) if self.session_exists else None
    async def fetchall(self):
        if "FROM messages" in self.last:
            return [("user", "Why was my dividend late?", "2026-12-14 10:00"),
                    ("assistant", "I don't have that information.", "2026-12-14 10:00:05")]
        return []


class _Conn:
    def __init__(self, cur): self.cur = cur
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    def cursor(self): return self.cur


class _Pool:
    def __init__(self, session_exists=True): self.session_exists = session_exists
    def connection(self): return _Conn(_Cursor(self.session_exists))


class _LLM:
    calls = 0
    mood = "calm"

    async def ainvoke(self, messages):
        assert "<transcript>" in messages[1].content
        _LLM.calls += 1
        return AIMessage(content=json.dumps({"question": "Late dividend", "tried": "Searched", "handoff_reason": "x",
                                             "mood": _LLM.mood, "next_step": "y",
                                             "suggestions": ["Hello, I'm looking into it.", "You should sell now."]}))


@pytest.fixture(autouse=True)
def memory_store(monkeypatch):
    """The assist store, in memory."""
    rows = {}

    async def load(pool, sid):
        return dict(rows[sid]) if sid in rows else None

    async def save(pool, sid, result):
        rows[sid] = {**result, "mood": rows.get(sid, result)["mood"]}

    monkeypatch.setattr(assist_store, "load", load)
    monkeypatch.setattr(assist_store, "save", save)
    _LLM.calls, _LLM.mood = 0, "calm"
    return rows


@pytest.fixture
def as_caller():
    def set_caller(authorities, user_id=None):
        app.dependency_overrides[get_principal] = lambda: Principal("someone", user_id, frozenset(authorities))
    app.dependency_overrides[get_llm] = lambda: _LLM()
    app.dependency_overrides[get_db_pool] = lambda: _Pool()
    yield set_caller
    app.dependency_overrides.clear()


def test_customer_cannot_use_assist(as_caller):
    as_caller([], user_id="1")
    assert TestClient(app).post("/api/v1/assist/s1").status_code == 403


def test_support_agent_gets_summary_without_unsafe_replies(as_caller):
    as_caller(["ROLE_SUPPORT", "support:chat"])
    r = TestClient(app).post("/api/v1/assist/s1")
    assert r.status_code == 200
    assert r.json()["suggestions"] == ["Hello, I'm looking into it."]


def test_session_that_never_reached_support_is_not_found(as_caller):
    as_caller(["ROLE_ADMIN"])
    app.dependency_overrides[get_db_pool] = lambda: _Pool(session_exists=False)
    assert TestClient(app).post("/api/v1/assist/s1").status_code == 404


def test_mood_is_judged_once_and_kept(as_caller):
    as_caller(["ROLE_SUPPORT", "support:chat"])
    client = TestClient(app)
    first = client.post("/api/v1/assist/s1").json()
    _LLM.mood = "frustrated"                   # a second judgment would differ
    again = client.post("/api/v1/assist/s1").json()
    assert (first["mood"], again["mood"], again["stored"], _LLM.calls) == ("calm", "calm", True, 1)
    refreshed = client.post("/api/v1/assist/s1?refresh=true").json()
    assert _LLM.calls == 2 and refreshed["mood"] == "calm"   # new suggestions, same mood


def test_unknown_mood_is_shown_but_not_stored(as_caller, memory_store):
    as_caller(["ROLE_SUPPORT", "support:chat"])
    _LLM.mood = "ecstatic"
    r = TestClient(app).post("/api/v1/assist/s1").json()
    assert r["mood"] == "unknown" and "s1" not in memory_store
