import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

pytestmark = pytest.mark.asyncio

async def test_update_session_title_success(mocker):
    # Mock the update_session_title service function
    mock_session = mocker.Mock(to_dict=lambda: {"id": 1, "session_id": "sess-123", "title": "New Title"})
    mocker.patch(
        "app.api.session_routes.user_session_service.update_session_title",
        return_value=mock_session
    )

    from app.core.deps import get_db_pool
    app.dependency_overrides[get_db_pool] = lambda: mocker.AsyncMock()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.put(
            "/api/v1/sessions/sess-123/title",
            json={"title": "New Title"}
        )

    app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"message": "Session title updated successfully."}

async def test_update_session_title_not_found(mocker):
    # Return None to simulate session not found
    mocker.patch(
        "app.api.session_routes.user_session_service.update_session_title",
        return_value=None
    )

    from app.core.deps import get_db_pool
    app.dependency_overrides[get_db_pool] = lambda: mocker.AsyncMock()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.put(
            "/api/v1/sessions/invalid-sess/title",
            json={"title": "New Title"}
        )

    app.dependency_overrides.clear()

    assert response.status_code == 404
    assert "not found" in response.json()["detail"]

async def test_delete_session_success(mocker):
    # Mock delete_user_session returning True
    mocker.patch(
        "app.api.session_routes.user_session_service.delete_user_session",
        return_value=True
    )

    from app.core.deps import get_db_pool
    app.dependency_overrides[get_db_pool] = lambda: mocker.AsyncMock()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.request(
            "DELETE",
            "/api/v1/sessions/sess-123",
            json={"user_id": "user_1"}  # Body embed=True implies nested but here it expects top level dict with user_id key
        )

    app.dependency_overrides.clear()

    assert response.status_code == 204

async def test_delete_session_not_found(mocker):
    # Mock returning False
    mocker.patch(
        "app.api.session_routes.user_session_service.delete_user_session",
        return_value=False
    )

    from app.core.deps import get_db_pool
    app.dependency_overrides[get_db_pool] = lambda: mocker.AsyncMock()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.request(
            "DELETE",
            "/api/v1/sessions/invalid-sess",
            json={"user_id": "user_1"}
        )

    app.dependency_overrides.clear()

    assert response.status_code == 404
