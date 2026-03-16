import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

pytestmark = pytest.mark.asyncio

async def test_list_user_sessions_success(mocker):
    # Mock the get_user_sessions service function
    mock_sessions = [
        mocker.Mock(to_dict=lambda: {
            "id": 1,
            "user_id": "test_user_1",
            "session_id": "sess-123",
            "title": "Test Chat",
            "created_at": "2023-10-27T10:00:00Z",
            "updated_at": "2023-10-27T10:05:00Z"
        })
    ]
    mocker.patch(
        "app.api.user_routes.get_user_sessions",
        return_value=mock_sessions
    )

    # We patch get_db_pool dependency
    # In FastAPI, it's often cleaner to use app.dependency_overrides
    from app.core.deps import get_db_pool
    app.dependency_overrides[get_db_pool] = lambda: mocker.AsyncMock()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/api/v1/users/test_user_1/sessions")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["session_id"] == "sess-123"
    assert data[0]["title"] == "Test Chat"

async def test_list_user_sessions_error(mocker):
    # Mock the get_user_sessions to raise an exception
    mocker.patch(
        "app.api.user_routes.get_user_sessions",
        side_effect=Exception("Database connection failed")
    )

    from app.core.deps import get_db_pool
    app.dependency_overrides[get_db_pool] = lambda: mocker.AsyncMock()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/api/v1/users/test_user_1/sessions")

    app.dependency_overrides.clear()

    assert response.status_code == 500
    assert "Failed to retrieve sessions" in response.json()["detail"]
