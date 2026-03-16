import pytest
from unittest.mock import AsyncMock
from app.services.connection_manager import ConnectionManager
import json

pytestmark = pytest.mark.asyncio

async def test_connect_user():
    manager = ConnectionManager()
    ws = AsyncMock()
    await manager.connect_user("session-1", ws)
    
    ws.accept.assert_called_once()
    assert "session-1" in manager.user_connections

async def test_disconnect_user():
    manager = ConnectionManager()
    ws = AsyncMock()
    await manager.connect_user("session-1", ws)
    await manager.disconnect_user("session-1")
    
    ws.close.assert_called_once()
    assert "session-1" not in manager.user_connections

async def test_admin_subscriptions():
    manager = ConnectionManager()
    ws1 = AsyncMock()
    ws2 = AsyncMock()
    
    await manager.connect_admin(ws1)
    await manager.connect_admin(ws2)
    
    await manager.subscribe_admin_to_session("session-2", ws1)
    await manager.subscribe_admin_to_session("session-2", ws2)
    
    assert "session-2" in manager.admin_subscriptions
    assert len(manager.admin_subscriptions["session-2"]) == 2
    
    # Send message to all subscribed
    await manager.send_to_admins("session-2", {"msg": "hello"})
    ws1.send_json.assert_called_once_with({"msg": "hello"})
    ws2.send_json.assert_called_once_with({"msg": "hello"})
    
    # Admin disconnects
    manager.disconnect_admin(ws1)
    assert ws1 not in manager.active_admins
    assert ws1 not in manager.admin_subscriptions["session-2"]

async def test_broadcast_to_all_admins():
    manager = ConnectionManager()
    ws1 = AsyncMock()
    
    await manager.connect_admin(ws1)
    await manager.broadcast_to_all_admins({"alert": "new"})
    
    ws1.send_json.assert_called_once_with({"alert": "new"})
