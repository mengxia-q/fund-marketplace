"""Stored agent-assist results, one per support session.

The customer's mood is judged once per session and kept, so every agent who opens the conversation
sees the same label instead of a new guess each time. Summaries and suggested replies can be
regenerated; the mood stays as first judged. A result whose mood is "unknown" is not stored, so the
next request tries again.
"""
import json
import logging
from typing import Optional

from psycopg_pool import AsyncConnectionPool

logger = logging.getLogger(__name__)

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS public.agent_assist (
    session_id  varchar(255) PRIMARY KEY,
    mood        varchar(20)  NOT NULL,
    result      jsonb        NOT NULL,
    created_at  timestamptz  NOT NULL DEFAULT now(),
    updated_at  timestamptz  NOT NULL DEFAULT now()
)"""

_table_ready = False


async def _ensure_table(conn) -> None:
    # The table is also in sql-script/postgres/01-schema.sql; this covers databases created before it.
    global _table_ready
    if not _table_ready:
        async with conn.cursor() as cur:
            await cur.execute(CREATE_SQL)
        _table_ready = True


async def load(pool: AsyncConnectionPool, session_id: str) -> Optional[dict]:
    """The stored result for the session (with its fixed mood), or None."""
    try:
        async with pool.connection() as conn:
            await _ensure_table(conn)
            async with conn.cursor() as cur:
                await cur.execute("SELECT mood, result FROM agent_assist WHERE session_id = %s", (session_id,))
                row = await cur.fetchone()
    except Exception as e:   # assist still works without the store
        logger.warning("ASSIST store read failed session=%s: %s", session_id, e)
        return None
    if not row:
        return None
    result = row[1] if isinstance(row[1], dict) else json.loads(row[1])
    return {**result, "mood": row[0]}


async def save(pool: AsyncConnectionPool, session_id: str, result: dict) -> None:
    """Store the result. The mood of an existing row is never changed."""
    try:
        async with pool.connection() as conn:
            await _ensure_table(conn)
            async with conn.cursor() as cur:
                await cur.execute(
                    "INSERT INTO agent_assist (session_id, mood, result) VALUES (%s, %s, %s) "
                    "ON CONFLICT (session_id) DO UPDATE SET result = EXCLUDED.result, updated_at = now()",
                    (session_id, result["mood"], json.dumps(result)))
    except Exception as e:
        logger.warning("ASSIST store write failed session=%s: %s", session_id, e)
