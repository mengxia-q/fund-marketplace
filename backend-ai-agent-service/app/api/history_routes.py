from fastapi import APIRouter, Depends, HTTPException
from psycopg_pool import AsyncConnectionPool
from app.core.deps import get_db_pool
from app.schemas.chat_schema import Message
from typing import List

router = APIRouter()

@router.get("/conversations/{session_id}", response_model=List[Message])
async def get_conversation_history(session_id: str, db_pool: AsyncConnectionPool = Depends(get_db_pool)):
    """
    Retrieve all messages for a specific conversation session.
    """
    async with db_pool.connection() as aconn:
        async with aconn.cursor() as acur:
            await acur.execute(
                """
                SELECT role, content, created_at
                FROM messages
                WHERE session_id = %s
                ORDER BY created_at;
                """,
                (session_id,)
            )
            rows = await acur.fetchall()
            if not rows:
                raise HTTPException(status_code=404, detail="Conversation not found")
            
            messages = [Message(role=row[0], content=row[1], created_at=row[2]) for row in rows]
            return messages
