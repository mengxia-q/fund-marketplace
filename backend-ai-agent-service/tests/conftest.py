import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock

# Import the FastAPI application instance
from app.main import app
from app.core.auth import Principal, get_principal

RAG_PERMISSIONS = frozenset({"rag:view", "rag:search", "rag:upload", "rag:delete"})


@pytest.fixture(autouse=True)
def authenticated_caller():
    """Route tests run as a logged-in user who also holds the RAG admin permissions.

    Authentication itself is tested in tests/security, against real signed tokens.
    """
    app.dependency_overrides[get_principal] = lambda: Principal(
        username="test_user_1", user_id="test_user_1", authorities=RAG_PERMISSIONS)
    yield
    app.dependency_overrides.pop(get_principal, None)


@pytest.fixture
def client() -> TestClient:
    """
    Returns a FastAPI TestClient for making HTTP requests to the application.
    """
    return TestClient(app)

@pytest.fixture
def mock_db_service(mocker):
    """
    Mock the DBService to prevent actual database connections during tests.
    """
    mock = MagicMock()
    mock.pg_pool = AsyncMock()
    
    # Example: Mocking a common async method
    # mock.get_user_by_id = AsyncMock(return_value={"id": 1, "username": "testuser"})
    
    # Patch the actual DBService class or instance where it is used in the app
    # This path needs to be adjusted based on how db_service is injected.
    return mocker.patch("app.api.user_routes.db_service", mock)

@pytest.fixture
def mock_agent_service(mocker):
    """
    Mock the AgentService (LangGraph/LangChain execution) to prevent actual LLM calls.
    """
    mock = AsyncMock()
    
    # We will define default mock returns in the specific tests, 
    # but we patch the global instance here.
    return mocker.patch("app.api.query_routes.agent_service", mock)
