import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

async def test_get_queue(client, mock_db):
    # Setup mock
    mock_db.fetch_all.side_effect = [
        [{"session_id": "session-1", "user_id": "user-1", "status": "QUEUED_FOR_HUMAN", "created_at": "...", "updated_at": "..."},
         {"session_id": "session-2", "user_id": "user-2", "status": "QUEUED_FOR_HUMAN", "created_at": "...", "updated_at": "..."}],
        [{"session_id": "session-1", "content": "Which funds do you offer?"},
         {"session_id": "session-2", "content": "Why was my dividend late?"}],
    ]

    response = client.get("/api/support/queue")
    assert response.status_code == 200
    data = response.json()
    # The payment problem goes first, although it joined the queue later.
    assert [d["session_id"] for d in data] == ["session-2", "session-1"]
    assert data[0]["priority"] == "urgent" and data[1]["priority"] == "normal"

    assert "QUEUED_FOR_HUMAN" in mock_db.fetch_all.call_args_list[0][0][0]

async def test_get_active_sessions(client, mock_db):
    mock_db.fetch_all.return_value = []
    response = client.get("/api/support/active")
    assert response.status_code == 200
    assert response.json() == []
    
    mock_db.fetch_all.assert_called_once()
    call_arg = mock_db.fetch_all.call_args[0][0]
    assert "HUMAN_SERVICING" in call_arg

async def test_get_history(client, mock_db):
    # We have two DB calls in get_history:
    # 1. AI messages
    # 2. Support messages
    
    mock_db.fetch_all.side_effect = [
        # First call: AI messages
        [{"role": "user", "content": "hello ai", "created_at": "2023-10-01"}],
        # Second call: Support messages
        [{"sender_type": "ADMIN", "content": "hello user", "created_at": "2023-10-02", "is_human": True}]
    ]
    
    response = client.get("/api/support/history/session-test")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    
    # Check mapping logic
    assert data[0]["sender_type"] == "USER" # mapped from role="user"
    assert data[1]["sender_type"] == "ADMIN"
    
async def test_get_user_history(client, mock_db):
    mock_db.fetch_one.return_value = {"user_id": "1"}  # the caller's own session
    mock_db.fetch_all.return_value = [
        {"sender_type": "USER", "content": "hi", "created_at": "2023", "is_human": False}
    ]
    response = client.get("/api/support/history/user/session-test")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["sender_type"] == "USER"

async def test_accept_session(client, mock_db, mock_manager):
    mock_db.fetch_one.return_value = {"session_id": "session-test"}

    response = client.post("/api/support/accept?session_id=session-test")
    assert response.status_code == 200

    # Verify DB update: only a session still in the queue can be taken
    sql = mock_db.fetch_one.call_args[0][0]
    assert "SET status = 'HUMAN_SERVICING'" in sql and "status = 'QUEUED_FOR_HUMAN'" in sql
    
    # Verify manager calls
    mock_manager.send_to_user.assert_called_once_with("session-test", {"type": "SYSTEM", "content": "An agent has joined the chat."})
    mock_manager.broadcast_to_all_admins.assert_called_once()
    
async def test_close_session(client, mock_db, mock_manager):
    mock_db.execute.return_value = None
    
    response = client.post("/api/support/close?session_id=session-test")
    assert response.status_code == 200
    
    # Verify DB update
    mock_db.execute.assert_called_once()
    assert "UPDATE sessions SET status = 'CLOSED'" in mock_db.execute.call_args[0][0]
    
    # Verify WS closes
    mock_manager.send_to_user.assert_called_once()
    mock_manager.disconnect_user.assert_called_once_with("session-test")


async def test_accept_a_session_already_taken_is_409(client, mock_db, mock_manager):
    mock_db.fetch_one.return_value = None
    response = client.post("/api/support/accept?session_id=session-test")
    assert response.status_code == 409
    mock_manager.send_to_user.assert_not_called()


async def test_user_history_of_someone_elses_session_is_empty(client, mock_db):
    mock_db.fetch_one.return_value = {"user_id": "2"}
    mock_db.fetch_all.return_value = [{"sender_type": "USER", "content": "secret", "created_at": "2023", "is_human": False}]
    response = client.get("/api/support/history/user/session-of-user-2")
    assert response.status_code == 200 and response.json() == []
    mock_db.fetch_all.assert_not_called()
