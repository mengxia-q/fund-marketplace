import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.asyncio

import pytest
from unittest.mock import AsyncMock, MagicMock
from app.api.routes import websocket_admin, websocket_user
from fastapi import WebSocketDisconnect

pytestmark = pytest.mark.asyncio

async def test_admin_websocket_success(mock_manager, mock_db, mocker):
    mock_websocket = AsyncMock()
    # Mock payload returned by get_ws_token
    mocker.patch("app.api.routes.get_ws_token", return_value={"sub": "admin123", "authorities": ["ROLE_ADMIN"]})
    
    # We want receive_json to return a SUBSCRIBE, then a MESSAGE, then raise Disconnect
    mock_websocket.receive_json.side_effect = [
        {"type": "SUBSCRIBE", "session_id": "session-123"},
        {"type": "MESSAGE", "session_id": "session-123", "content": "hi user"},
        WebSocketDisconnect()
    ]
    
    # Mock DB execute
    mock_db.execute.return_value = None
    
    # Call the endpoint handler directly
    await websocket_admin(mock_websocket, token="valid")
    
    # Asserts
    mock_manager.connect_admin.assert_called_once_with(mock_websocket)
    mock_manager.subscribe_admin_to_session.assert_called_once_with("session-123", mock_websocket)
    mock_db.execute.assert_called_once()
    mock_manager.send_to_user.assert_called_once()
    mock_manager.disconnect_admin.assert_called_once_with(mock_websocket)


async def test_user_websocket_success(mock_manager, mock_db):
    mock_websocket = AsyncMock()
    
    mock_websocket.receive_json.side_effect = [
        {"content": "Hello an agent please"},
        WebSocketDisconnect()
    ]
    
    mock_db.execute.return_value = None
    
    await websocket_user(mock_websocket, session_id="session-123")
    
    mock_manager.connect_user.assert_called_once_with("session-123", mock_websocket)
    mock_db.execute.assert_called_once()
    mock_manager.send_to_admins.assert_called_once()
    mock_manager.disconnect_user.assert_called_once_with("session-123")
