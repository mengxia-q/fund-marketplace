import pytest
from httpx import AsyncClient, ASGITransport
from datetime import datetime
from app.main import app

pytestmark = pytest.mark.asyncio

async def test_get_conversation_history_success(mocker):
    # History routes use raw asyncpg connections via db_pool.connection()
    mock_pool = mocker.MagicMock()
    mock_conn = mocker.MagicMock()
    mock_cursor = mocker.AsyncMock()

    # Setup the async with block chain
    # mock_pool.connection() returns an async context manager (mock_conn)
    mock_pool.connection.return_value.__aenter__.return_value = mock_conn
    # mock_conn.cursor() returns an async context manager (mock_cursor)
    mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor

    # Setup fetchall return value
    dt = datetime.utcnow()
    mock_cursor.fetchall.return_value = [
        ("user", "Hello", dt),
        ("ai", "Hi there", dt)
    ]

    from app.core.deps import get_db_pool
    app.dependency_overrides[get_db_pool] = lambda: mock_pool

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/conversations/sess-123")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["role"] == "user"
    assert data[0]["content"] == "Hello"
    assert data[1]["role"] == "ai"

async def test_get_conversation_history_not_found(mocker):
    mock_pool = mocker.MagicMock()
    mock_conn = mocker.MagicMock()
    mock_cursor = mocker.AsyncMock()

    mock_pool.connection.return_value.__aenter__.return_value = mock_conn
    mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor

    # Return empty list to trigger 404
    mock_cursor.fetchall.return_value = []

    from app.core.deps import get_db_pool
    app.dependency_overrides[get_db_pool] = lambda: mock_pool

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/conversations/invalid-sess")

    app.dependency_overrides.clear()

    assert response.status_code == 404
    assert "not found" in response.json()["detail"]
