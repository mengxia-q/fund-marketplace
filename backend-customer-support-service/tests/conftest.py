import os

# Required settings must exist before the app is imported; tests never use real values.
os.environ.setdefault("JWT_SECRET", "test-secret-for-pytest-only-0123456789")
os.environ.setdefault("DB_URL", "postgresql://test:test@localhost:5432/test")

import pytest
from fastapi.testclient import TestClient
import httpx
from unittest.mock import AsyncMock, MagicMock
from app.main import app
from app.api.routes import router, ws_router
from app.core.security import get_current_agent, get_current_customer, get_ws_token

# Mock the database
@pytest.fixture
def mock_db(mocker):
    db_mock = AsyncMock()
    # Mock databases.Database methods
    db_mock.fetch_all = AsyncMock(return_value=[])
    db_mock.fetch_one = AsyncMock(return_value=None)
    db_mock.execute = AsyncMock(return_value=None)
    
    # Patch the global db instance in app.db.database
    mocker.patch("app.db.database.db", db_mock)
    
    # Also patch wherever it's imported just in case
    mocker.patch("app.api.routes.db", db_mock)
    mocker.patch("app.main.db", db_mock)  # the app's lifespan connects at startup
    mocker.patch("app.services.kafka_consumer.db", db_mock)
    return db_mock

# Mock the Kafka Consumer Service
@pytest.fixture
def mock_kafka(mocker):
    kafka_mock = AsyncMock()
    # Path the global kafka_consumer instance
    mocker.patch("app.main.kafka_consumer", kafka_mock)
    return kafka_mock

# Mock the Connection Manager
@pytest.fixture
def mock_manager(mocker):
    manager_mock = MagicMock()
    # WebSocket operations
    manager_mock.connect_user = AsyncMock()
    manager_mock.disconnect_user = AsyncMock()
    manager_mock.connect_admin = AsyncMock()
    manager_mock.disconnect_admin = MagicMock() # not async in code
    manager_mock.subscribe_admin_to_session = AsyncMock()
    manager_mock.send_to_user = AsyncMock()
    manager_mock.send_to_admins = AsyncMock()
    manager_mock.broadcast_to_all_admins = AsyncMock()
    
    mocker.patch("app.api.routes.manager", manager_mock)
    mocker.patch("app.services.kafka_consumer.manager", manager_mock)
    return manager_mock

# Mock current agent and customer dependencies
async def override_get_current_admin():
    return {"sub": "admin123", "authorities": ["ROLE_ADMIN"]}

async def override_get_current_customer():
    return {"sub": "user1", "userId": 1, "authorities": ["user"]}

# Mock websocket token dependency
async def override_get_ws_token():
    return {"sub": "admin123", "authorities": ["ROLE_ADMIN"]}

@pytest.fixture
def client(mock_db, mock_kafka, mock_manager):
    app.dependency_overrides[get_current_agent] = override_get_current_admin
    app.dependency_overrides[get_current_customer] = override_get_current_customer
    app.dependency_overrides[get_ws_token] = override_get_ws_token
    
    with TestClient(app) as test_client:
        yield test_client
        
    app.dependency_overrides.clear()
