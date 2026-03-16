import pytest
import json
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.schemas.chat_schema import ChatRequest

pytestmark = pytest.mark.asyncio

async def test_chat_invoke_success(mocker):
    # Mock services used in chat_invoke
    mocker.patch("app.api.query_routes.create_user_session", new_callable=mocker.AsyncMock)
    mocker.patch("app.api.query_routes.update_session_title", new_callable=mocker.AsyncMock)
    mocker.patch("app.api.query_routes.save_message", new_callable=mocker.AsyncMock)
    mocker.patch("app.api.query_routes.agent_service.invoke_agent", return_value="Test answer", new_callable=mocker.AsyncMock)

    # Mock DB pool and Agent dependency
    from app.core.deps import get_db_pool, get_agent
    app.dependency_overrides[get_db_pool] = lambda: mocker.AsyncMock()
    app.dependency_overrides[get_agent] = lambda: mocker.MagicMock()

    # The router uses request.app.state.db_pool, so we need to inject it into the app state for the test
    # Avoid MagicMock on app.state to prevent RecursionError from ASGI/Starlette
    class MockDBPool:
        pass
    app.state.db_pool = MockDBPool()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/chat/invoke",
            json={"query": "Hello", "session_id": "sess-1", "user_id": "user-1"}
        )

    app.dependency_overrides.clear()
    delattr(app.state, 'db_pool')

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "Test answer"
    assert data["session_id"] == "sess-1"


async def test_chat_stream_success(mocker):
    mocker.patch("app.api.query_routes.create_user_session", new_callable=mocker.AsyncMock)
    mocker.patch("app.api.query_routes.update_session_title", new_callable=mocker.AsyncMock)
    mocker.patch("app.api.query_routes.save_message", new_callable=mocker.AsyncMock)

    # Mock the async generator for astream_agent_events
    async def mock_astream(*args, **kwargs):
        yield 'event: message\ndata: {"delta": "Hello"}\n\n'
        yield 'event: message\ndata: {"delta": " World"}\n\n'
        yield 'event: message\ndata: {"final": "Hello World"}\n\n'

    mocker.patch("app.api.query_routes.agent_service.astream_agent_events", side_effect=mock_astream)

    from app.core.deps import get_agent
    app.dependency_overrides[get_agent] = lambda: mocker.MagicMock()
    class MockDBPool:
        pass
    app.state.db_pool = MockDBPool()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get(
            "/api/v1/chat/stream",
            params={"query": "Hi", "user_id": "user-1", "session_id": "sess-1"}
        )

    app.dependency_overrides.clear()
    delattr(app.state, 'db_pool')

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/event-stream; charset=utf-8"
    
    # Read the streamed response directly
    content = response.content.decode("utf-8")
    assert "data: {\"delta\": \"Hello\"}" in content
    assert "data: {\"delta\": \" World\"}" in content
