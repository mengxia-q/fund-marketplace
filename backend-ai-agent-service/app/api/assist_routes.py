import logging

from fastapi import APIRouter, Depends, HTTPException, status
from langchain_core.messages import HumanMessage, SystemMessage
from psycopg_pool import AsyncConnectionPool

from app.core.auth import Principal, get_principal
from app.core.deps import get_db_pool, get_llm
from app.services import assist_store
from app.services.agent_assist import ASSIST_SYSTEM_PROMPT, UNKNOWN_MOOD, build_transcript, parse_assist

logger = logging.getLogger(__name__)
router = APIRouter()

SUPPORT_AUTHORITIES = {"ROLE_ADMIN", "ROLE_SUPPORT", "support:chat"}


async def get_support_agent(principal: Principal = Depends(get_principal)) -> Principal:
    """Support staff, the same set the support service accepts."""
    if not SUPPORT_AUTHORITIES & set(principal.authorities):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Support staff only")
    return principal


@router.post("/assist/{session_id}", summary="Summary and suggested replies for a support agent")
async def assist(session_id: str,
                 refresh: bool = False,
                 agent: Principal = Depends(get_support_agent),
                 db_pool: AsyncConnectionPool = Depends(get_db_pool),
                 llm=Depends(get_llm)):
    async with db_pool.connection() as conn:
        async with conn.cursor() as cur:
            # Only conversations that reached support; any other session is reported as not found.
            await cur.execute("SELECT 1 FROM sessions WHERE session_id = %s", (session_id,))
            if not await cur.fetchone():
                raise HTTPException(status.HTTP_404_NOT_FOUND, detail="No support session with this id")
            await cur.execute(
                "SELECT role, content, created_at FROM messages WHERE session_id = %s", (session_id,))
            ai_rows = await cur.fetchall()
            await cur.execute(
                "SELECT sender_type, content, created_at FROM chat_history WHERE session_id = %s", (session_id,))
            support_rows = await cur.fetchall()

    messages = [{"speaker": "customer" if r[0] in ("user", "human") else "assistant", "content": r[1], "at": r[2]}
                for r in ai_rows if r[0] in ("user", "human", "ai", "assistant")]
    messages += [{"speaker": "customer" if r[0] == "USER" else "agent", "content": r[1], "at": r[2]}
                 for r in support_rows]
    messages.sort(key=lambda m: str(m["at"] or ""))
    if not messages:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="This conversation has no messages yet")

    # Judged once per session: every agent sees the same summary and mood unless they ask for new ones.
    stored = await assist_store.load(db_pool, session_id)
    if stored and not refresh:
        return {**stored, "stored": True}

    try:
        reply = await llm.ainvoke([SystemMessage(content=ASSIST_SYSTEM_PROMPT),
                                   HumanMessage(content=build_transcript(messages))])
        result = parse_assist(getattr(reply, "content", "") if not isinstance(getattr(reply, "content", ""), list)
                              else " ".join(str(p.get("text", p)) if isinstance(p, dict) else str(p) for p in reply.content))
    except Exception as e:  # the console shows the transcript without assist
        logger.warning("ASSIST failed session=%s: %s", session_id, e)
        result = None
    if result is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="Assist is unavailable right now")
    result["messages"] = len(messages)
    if stored:
        result["mood"] = stored["mood"]      # the mood stays as first judged
    if result["mood"] != UNKNOWN_MOOD:
        await assist_store.save(db_pool, session_id, result)
    logger.info("ASSIST session=%s agent=%s messages=%d suggestions=%d dropped=%d mood=%s refresh=%s",
                session_id, agent.username, len(messages), len(result["suggestions"]), result["dropped"],
                result["mood"], refresh)
    return {**result, "stored": False}
