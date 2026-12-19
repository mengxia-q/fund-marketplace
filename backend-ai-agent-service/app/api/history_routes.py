from fastapi import APIRouter, Depends, HTTPException
from psycopg_pool import AsyncConnectionPool
from app.core.auth import Principal, get_end_user
from app.core.deps import get_db_pool
from app.schemas.chat_schema import Message
from typing import List

router = APIRouter()

@router.get("/conversations/{session_id}", response_model=List[Message])
async def get_conversation_history(
    session_id: str,
    db_pool: AsyncConnectionPool = Depends(get_db_pool),
    principal: Principal = Depends(get_end_user),
):
    """
    Retrieve all messages for a conversation session owned by the caller.
    Someone else's session is reported as not found, so session ids cannot be probed.
    """
    async with db_pool.connection() as aconn:
        async with aconn.cursor() as acur:
            await acur.execute(
                """
                SELECT m.role, m.content, m.created_at
                FROM messages m
                JOIN user_conversations c ON c.session_id = m.session_id
                WHERE m.session_id = %s AND c.user_id = %s
                ORDER BY m.created_at;
                """,
                (session_id, principal.user_id)
            )
            rows = await acur.fetchall()
            if not rows:
                raise HTTPException(status_code=404, detail="Conversation not found")
            
            messages = [Message(role=row[0], content=row[1], created_at=row[2]) for row in rows]
            return messages
