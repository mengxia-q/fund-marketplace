import uuid
import json
from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks, Header
from starlette.responses import StreamingResponse
from loguru import logger
from langchain_core.runnables import Runnable
from app.core.deps import get_agent
from app.schemas.chat_schema import ChatRequest, ChatResponse, MessageCreate
from app.services import agent_service
from app.services.user_session_service import (
    create_user_session,
    get_session_by_id,
    update_session_title,
)
from psycopg_pool import AsyncConnectionPool
from app.services.chat_service import save_message

router = APIRouter(tags=["Agent"])

@router.post("/chat/invoke", response_model=ChatResponse, summary="Non-stream chat")
async def chat_invoke(
    request: Request,
    chat_request: ChatRequest,
    agent: Runnable = Depends(get_agent),
) -> ChatResponse:
    """
    Single-turn non-streaming chat.
    """
    db_pool: AsyncConnectionPool = request.app.state.db_pool
    user_id = chat_request.user_id
    session_id = chat_request.session_id or str(uuid.uuid4())
    try:
        # Ensure the session is associated with the user and auto-title if new
        session = await create_user_session(db_pool, user_id=user_id, session_id=session_id)
        if not session.title:
            new_title = chat_request.query[:50]
            await update_session_title(db_pool, session_id, new_title)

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
    user_id: str | None = None,
    x_user_id: str | None = Header(None, alias="X-User-Id"),
    session_id: str | None = None,
    agent: Runnable = Depends(get_agent),
):
    """
    Streams the agent's execution events as Server-Sent Events (SSE).
    """
    actual_user_id = x_user_id or user_id
    if not actual_user_id:
        raise HTTPException(status_code=400, detail="User ID is required")

    db_pool: AsyncConnectionPool = request.app.state.db_pool
    session_id = session_id or str(uuid.uuid4())

    # Ensure the session is associated with the user and auto-title if new
    session = await create_user_session(db_pool, user_id=actual_user_id, session_id=session_id)
    if not session.title:
        new_title = query[:50]
        await update_session_title(db_pool, session_id, new_title)

    await save_message(db_pool, session_id, MessageCreate(role="user", content=query))

    async def stream_generator():
        full_response = ""
        try:
            async for sse_chunk in agent_service.astream_agent_events(agent, query, session_id, user_id=actual_user_id):
                # 1) 透传服务层已序列化好的 SSE 块（event:/data:/空行）
                yield sse_chunk

                # 2) 仅解析 data 行，累计回复文本用于落库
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

                    delta = data.get("delta")
                    if isinstance(delta, str) and delta:
                        full_response += delta
                        continue

                    final_text = data.get("final")
                    if isinstance(final_text, str) and final_text and not full_response:
                        full_response = final_text
        finally:
            # 不再发送 end：service 已发送
            if full_response:
                background_tasks.add_task(save_message, db_pool, session_id, MessageCreate(role="assistant", content=full_response))

    headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    return StreamingResponse(stream_generator(), media_type="text/event-stream", headers=headers)
