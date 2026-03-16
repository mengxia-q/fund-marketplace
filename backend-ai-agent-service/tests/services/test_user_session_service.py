import pytest
from datetime import datetime
from app.services.user_session_service import (
    create_user_session, 
    get_user_sessions,
    get_session_by_id,
    update_session_title,
    delete_user_session,
    UserSession
)

pytestmark = pytest.mark.asyncio

async def test_create_user_session(mocker):
    mock_pool = mocker.MagicMock()
    mock_conn = mocker.MagicMock()
    mock_cursor = mocker.AsyncMock()

    mock_pool.connection.return_value.__aenter__.return_value = mock_conn
    mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
    
    dt = datetime.utcnow()
    mock_cursor.fetchone.return_value = (1, "user1", "sess1", "Title", dt, dt)

    session = await create_user_session(mock_pool, "user1", "sess1", "Title")

    assert isinstance(session, UserSession)
    assert session.session_id == "sess1"
    assert session.title == "Title"
    mock_cursor.execute.assert_called_once()


async def test_get_user_sessions(mocker):
    mock_pool = mocker.MagicMock()
    mock_conn = mocker.MagicMock()
    mock_cursor = mocker.AsyncMock()

    mock_pool.connection.return_value.__aenter__.return_value = mock_conn
    mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
    
    dt = datetime.utcnow()
    mock_cursor.fetchall.return_value = [
        (1, "user1", "sess1", "Title 1", dt, dt),
        (2, "user1", "sess2", "Title 2", dt, dt)
    ]

    sessions = await get_user_sessions(mock_pool, "user1")

    assert len(sessions) == 2
    assert sessions[0].session_id == "sess1"
    assert sessions[1].session_id == "sess2"


async def test_get_session_by_id_found(mocker):
    mock_pool = mocker.MagicMock()
    mock_conn = mocker.MagicMock()
    mock_cursor = mocker.AsyncMock()

    mock_pool.connection.return_value.__aenter__.return_value = mock_conn
    mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
    
    dt = datetime.utcnow()
    mock_cursor.fetchone.return_value = (1, "user1", "sess1", "Title 1", dt, dt)

    session = await get_session_by_id(mock_pool, "sess1")

    assert session is not None
    assert session.session_id == "sess1"

async def test_get_session_by_id_not_found(mocker):
    mock_pool = mocker.MagicMock()
    mock_conn = mocker.MagicMock()
    mock_cursor = mocker.AsyncMock()

    mock_pool.connection.return_value.__aenter__.return_value = mock_conn
    mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
    
    mock_cursor.fetchone.return_value = None

    session = await get_session_by_id(mock_pool, "sess1")

    assert session is None

async def test_update_session_title(mocker):
    mock_pool = mocker.MagicMock()
    mock_conn = mocker.MagicMock()
    mock_cursor = mocker.AsyncMock()

    mock_pool.connection.return_value.__aenter__.return_value = mock_conn
    mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
    
    dt = datetime.utcnow()
    mock_cursor.fetchone.return_value = (1, "user1", "sess1", "New Title", dt, dt)

    session = await update_session_title(mock_pool, "sess1", "New Title")

    assert session is not None
    assert session.title == "New Title"

async def test_delete_user_session_success(mocker):
    mock_pool = mocker.MagicMock()
    mock_conn = mocker.MagicMock()
    mock_cursor = mocker.AsyncMock()

    mock_pool.connection.return_value.__aenter__.return_value = mock_conn
    mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
    
    mock_cursor.rowcount = 1

    result = await delete_user_session(mock_pool, "sess1", "user1")

    assert result is True
