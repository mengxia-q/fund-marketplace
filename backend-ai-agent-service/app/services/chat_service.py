from psycopg_pool import AsyncConnectionPool
from app.schemas.chat_schema import MessageCreate

async def save_message(db_pool: AsyncConnectionPool, session_id: str, message: MessageCreate):
    """
    Save a message to the database.
    """
    async with db_pool.connection() as aconn:
        async with aconn.cursor() as acur:
            await acur.execute(
                """
                INSERT INTO messages (session_id, role, content)
                VALUES (%s, %s, %s);
                """,
                (session_id, message.role, message.content)
            )
