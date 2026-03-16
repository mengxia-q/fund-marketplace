import pytest
from unittest.mock import AsyncMock, patch
from app.services.kafka_consumer import KafkaConsumerService

pytestmark = pytest.mark.asyncio

async def test_handle_handoff_existing_session(mock_db, mock_manager):
    consumer = KafkaConsumerService()
    
    # Mock DB to say session exists
    mock_db.fetch_one.return_value = {"session_id": "session-123"}
    
    payload = {
        "session_id": "session-123",
        "user_id": "user-456"
    }
    
    await consumer.handle_handoff(payload)
    
    mock_db.fetch_one.assert_called_once()
    mock_db.execute.assert_called_once()
    assert "UPDATE sessions SET status" in mock_db.execute.call_args[0][0]
    
    mock_manager.broadcast_to_all_admins.assert_called_once()

async def test_handle_handoff_new_session(mock_db, mock_manager):
    consumer = KafkaConsumerService()
    consumer.consumer = AsyncMock() # keep it fake
    
    # Mock DB to say session DOES NOT exist
    mock_db.fetch_one.return_value = None
    
    payload = {
        "session_id": "session-new",
        "user_id": "user-456"
    }
    
    await consumer.handle_handoff(payload)
    
    mock_db.fetch_one.assert_called_once()
    mock_db.execute.assert_called_once()
    assert "INSERT INTO sessions" in mock_db.execute.call_args[0][0]
    
    # Assert proper broadcast
    mock_manager.broadcast_to_all_admins.assert_called_once_with({
        "type": "NEW_SESSION",
        "session_id": "session-new",
        "user_id": "user-456",
        "status": "QUEUED_FOR_HUMAN"
    })
