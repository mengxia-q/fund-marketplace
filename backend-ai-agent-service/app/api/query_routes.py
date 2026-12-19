import uuid
import json
from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from starlette.responses import StreamingResponse
from loguru import logger
from langchain_core.runnables import Runnable
from app.core.auth import Principal, get_end_user
from app.core.deps import get_agent
from app.schemas.chat_schema import ChatRequest, ChatResponse, MessageCreate
from app.services import agent_service
from app.services.user_session_service import (
    SessionOwnershipError,
    create_user_session,
    update_session_title,
)
from psycopg_pool import AsyncConnectionPool
from app.services.chat_service import save_message

router = APIRouter(tags=["Agent"])


async def _open_session(db_pool: AsyncConnectionPool, user_id: str, session_id: str, query: str):
    """Attach the session to the caller; a session that belongs to someone else is reported as not found."""
    try:
        session = await create_user_session(db_pool, user_id=user_id, session_id=session_id)
    except SessionOwnershipError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if not session.title:
        await update_session_title(db_pool, session_id, query[:50])

@router.post("/chat/invoke", response_model=ChatResponse, summary="Non-stream chat")
async def chat_invoke(
    request: Request,
    chat_request: ChatRequest,
    agent: Runnable = Depends(get_agent),
    principal: Principal = Depends(get_end_user),
) -> ChatResponse:
    """
    Single-turn non-streaming chat. The user is the token's user; any user_id in the body is ignored.
    """
    db_pool: AsyncConnectionPool = request.app.state.db_pool
    user_id = principal.user_id
    session_id = chat_request.session_id or str(uuid.uuid4())
    await _open_session(db_pool, user_id, session_id, chat_request.query)
    try:
        await save_message(db_pool, session_id, MessageCreate(role="user", content=chat_request.query))
        answer = await agent_service.invoke_agent(agent, chat_request.query, session_id, user_id=user_id)
        await save_message(db_pool, session_id, MessageCreate(role="assistant", content=answer))
        return ChatResponse(answer=answer, session_id=session_id)
    except Exception as e:
        logger.error(f"Agent failed [session={session_id}]: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent execution failed: {e}",
        )

@router.get("/chat/stream", summary="Stream agent events via SSE")
async def chat_stream(
    request: Request,
    query: str,
    background_tasks: BackgroundTasks,
    session_id: str | None = None,
    agent: Runnable = Depends(get_agent),
    principal: Principal = Depends(get_end_user),
):
    """
    Streams the agent's execution events as Server-Sent Events (SSE).
    The user is the token's user. A user_id query parameter or X-User-Id header is ignored.
    """
    actual_user_id = principal.user_id
    db_pool: AsyncConnectionPool = request.app.state.db_pool
    session_id = session_id or str(uuid.uuid4())
    await _open_session(db_pool, actual_user_id, session_id, query)

    await save_message(db_pool, session_id, MessageCreate(role="user", content=query))

    async def stream_generator():
        full_response = ""
        try:
            async for sse_chunk in agent_service.astream_agent_events(agent, query, session_id, user_id=actual_user_id):
                # 1) Pass through the SSE blocks the service layer already serialised (event:/data:/blank line)
                yield sse_chunk

                # 2) Parse only the data lines and accumulate the reply text to store it
                for line in sse_chunk.splitlines():
                    if not line.startswith("data: "):
                        continue
                    payload = line[len("data: "):].strip()
                    if not payload or payload == "[DONE]":
                        continue
                    try:
                        data = json.loads(payload)
                    except json.JSONDecodeError:
                        continue

                    replace = data.get("replace")
                    if isinstance(replace, str):
                        full_response = replace
                        continue

                    delta = data.get("delta")
                    if isinstance(delta, str) and delta:
                        full_response += delta
                        continue

                    final_text = data.get("final")
                    if isinstance(final_text, str) and final_text and not full_response:
                        full_response = final_text
        finally:
            # No end event here: the service layer already sent it
            if full_response:
                background_tasks.add_task(save_message, db_pool, session_id, MessageCreate(role="assistant", content=full_response))

    headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    return StreamingResponse(stream_generator(), media_type="text/event-stream", headers=headers)
