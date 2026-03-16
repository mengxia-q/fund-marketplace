import psycopg
from typing import List, Optional
from datetime import datetime
from psycopg_pool import AsyncConnectionPool # Import AsyncConnectionPool

from app.core.config import settings

class UserSession:
    def __init__(self, id: int, user_id: str, session_id: str, title: Optional[str], created_at: datetime, updated_at: datetime):
        self.id = id
        self.user_id = user_id
        self.session_id = session_id
        self.title = title
        self.created_at = created_at
        self.updated_at = updated_at

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "title": self.title,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

async def create_user_session(db_pool: AsyncConnectionPool, user_id: str, session_id: str, title: Optional[str] = None) -> UserSession:
    async with db_pool.connection() as aconn:
        async with aconn.cursor() as acur:
            await acur.execute(
                """
                INSERT INTO user_conversations (user_id, session_id, title)
                VALUES (%s, %s, %s)
                ON CONFLICT (session_id) DO UPDATE SET
                    user_id = EXCLUDED.user_id,
                    title = EXCLUDED.title,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id, user_id, session_id, title, created_at, updated_at;
                """,
                (user_id, session_id, title)
            )
            row = await acur.fetchone()
            if row:
                return UserSession(*row)
            raise Exception("Failed to create or update user session.")

async def get_user_sessions(db_pool: AsyncConnectionPool, user_id: str, limit: int = 20, offset: int = 0) -> List[UserSession]:
    async with db_pool.connection() as aconn:
        async with aconn.cursor() as acur:
            await acur.execute(
                """
                SELECT id, user_id, session_id, title, created_at, updated_at
                FROM user_conversations
                WHERE user_id = %s
                ORDER BY updated_at DESC
                LIMIT %s OFFSET %s;
                """,
                (user_id, limit, offset)
            )
            rows = await acur.fetchall()
            return [UserSession(*row) for row in rows]

async def get_session_by_id(db_pool: AsyncConnectionPool, session_id: str) -> Optional[UserSession]:
    async with db_pool.connection() as aconn:
        async with aconn.cursor() as acur:
            await acur.execute(
                """
                SELECT id, user_id, session_id, title, created_at, updated_at
                FROM user_conversations
                WHERE session_id = %s;
                """,
                (session_id,)
            )
            row = await acur.fetchone()
            if row:
                return UserSession(*row)
            return None

async def update_session_title(db_pool: AsyncConnectionPool, session_id: str, title: str) -> Optional[UserSession]:
    async with db_pool.connection() as aconn:
        async with aconn.cursor() as acur:
            await acur.execute(
                """
                UPDATE user_conversations
                SET title = %s, updated_at = CURRENT_TIMESTAMP
                WHERE session_id = %s
                RETURNING id, user_id, session_id, title, created_at, updated_at;
                """,
                (title, session_id)
            )
            row = await acur.fetchone()
            if row:
                return UserSession(*row)
            return None


async def delete_user_session(db_pool: AsyncConnectionPool, session_id: str, user_id: str) -> bool:
    """Deletes a session, ensuring the user owns it. Returns True if deleted."""
    async with db_pool.connection() as aconn:
        async with aconn.cursor() as acur:
            # The ON DELETE CASCADE in the DB will handle deleting associated messages.
            await acur.execute(
                """
                DELETE FROM user_conversations
                WHERE session_id = %s AND user_id = %s;
                """,
                (session_id, user_id)
            )
            # acur.rowcount is the number of rows affected by the last command.
            return acur.rowcount > 0
