from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status, Query
from typing import List, Optional
from app.core.config import settings
from app.core.security import (get_current_agent, get_current_customer, get_ws_token, is_staff, is_admin,
                               customer_id)
from app.db.database import db
from app.services.connection_manager import manager
from app.services.priority import RANK, classify
from loguru import logger
import httpx
import json

router = APIRouter()
ws_router = APIRouter()

# --- HTTP Endpoints ---

@router.get("/queue", dependencies=[Depends(get_current_agent)])
async def get_queue():
    """List sessions waiting for human support."""
    query = """
        SELECT session_id, user_id, status, created_at, updated_at 
        FROM sessions 
        WHERE status = 'QUEUED_FOR_HUMAN' 
        ORDER BY updated_at ASC
    """
    sessions = [dict(row) for row in await db.fetch_all(query)]
    if not sessions:
        return sessions
    # Priority from what the customer wrote, to the assistant and in the support chat.
    written = {s["session_id"]: [] for s in sessions}
    try:
        rows = await db.fetch_all(
            "SELECT session_id, content FROM messages WHERE session_id = ANY($1::text[]) AND role IN ('user', 'human') "
            "UNION ALL SELECT session_id, content FROM chat_history WHERE session_id = ANY($1::text[]) AND sender_type = 'USER'",
            list(written))
        for r in rows:
            written[r["session_id"]].append(str(r["content"] or ""))
    except Exception as e:  # the queue still works, every conversation as normal
        logger.warning(f"Queue priority unavailable: {e}")
    for s in sessions:
        s.update(classify(written[s["session_id"]]))
    sessions.sort(key=lambda s: RANK[s["priority"]])   # stable: oldest first within a level
    return sessions

@router.get("/active", dependencies=[Depends(get_current_agent)])
async def get_active_sessions():
    """List sessions currently being serviced by humans."""
    query = """
        SELECT session_id, user_id, status, admin_id, created_at, updated_at 
        FROM sessions 
        WHERE status = 'HUMAN_SERVICING' 
        ORDER BY updated_at DESC
    """
    rows = await db.fetch_all(query)
    return [dict(row) for row in rows]

@router.get("/history/{session_id}", dependencies=[Depends(get_current_agent)])
async def get_history(session_id: str):
    """Get chat history for a session, merging AI agent history and support history."""
    
    # 1. Fetch from AI Agent's messages table
    # Note: 'messages' table schema assumed from AI Agent service: role, content, created_at
    query_ai = """
        SELECT role, content, created_at
        FROM messages
        WHERE session_id = $1
    """
    try:
        rows_ai = await db.fetch_all(query_ai, session_id)
        logger.info(f"AI messages found: {len(rows_ai)}")
    except Exception as e:
        logger.warning(f"Could not fetch from messages table: {e}")
        rows_ai = []

    # 2. Fetch from Customer Support's chat_history table
    query_support = """
        SELECT sender_type, content, created_at, is_human 
        FROM chat_history 
        WHERE session_id = $1 
    """
    rows_support = await db.fetch_all(query_support, session_id)
    logger.info(f"Support messages found: {len(rows_support)}")
    
    combined = []
    
    # Process AI messages
    for row in rows_ai:
        # Map 'role' to 'sender_type'
        # user -> USER
        # assistant -> AI
        # system -> SYSTEM (optional)
        role = row['role']
        if role == 'user':
            sender_type = 'USER'
        elif role == 'assistant':
            sender_type = 'AI'
        else:
            sender_type = 'SYSTEM'
            
        combined.append({
            "sender_type": sender_type,
            "content": row['content'],
            "created_at": row['created_at'],
            "is_human": False
        })
        
    # Process Support messages
    for row in rows_support:
        combined.append({
            "sender_type": row['sender_type'],
            "content": row['content'],
            "created_at": row['created_at'],
            "is_human": row['is_human']
        })
        
    # Sort by created_at
    combined.sort(key=lambda x: x['created_at'])
    
    return combined

async def _session_owned_by(session_id: str, user_id: Optional[str]) -> bool:
    row = await db.fetch_one("SELECT user_id FROM sessions WHERE session_id = $1", session_id)
    return bool(row) and user_id is not None and str(row["user_id"]) == user_id


@router.get("/history/user/{session_id}")
async def get_user_history(session_id: str, customer: dict = Depends(get_current_customer)):
    """Support chat history of one of the caller's own sessions. A session that never reached
    support, or that belongs to someone else, has no history for this caller."""
    if not await _session_owned_by(session_id, customer_id(customer)):
        return []
    query_support = """
        SELECT sender_type, content, created_at, is_human 
        FROM chat_history 
        WHERE session_id = $1 
        ORDER BY created_at ASC
    """
    rows = await db.fetch_all(query_support, session_id)
    return [dict(row) for row in rows]

@router.post("/accept", dependencies=[Depends(get_current_agent)])
async def accept_session(session_id: str, admin: dict = Depends(get_current_agent)):
    """Admin accepts a session."""
    # admin_id = admin.get("sub") # Assuming 'sub' is the admin ID
    # For now, we'll just use 'admin' as ID if not present
    admin_id = admin.get("sub", "admin")
    
    # Take the session only if it is still waiting, so two agents cannot take the same customer.
    taken = await db.fetch_one(
        "UPDATE sessions SET status = 'HUMAN_SERVICING', admin_id = $1, updated_at = NOW() "
        "WHERE session_id = $2 AND status = 'QUEUED_FOR_HUMAN' RETURNING session_id",
        admin_id, session_id
    )
    if not taken:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This session is no longer waiting in the queue")
    
    # Notify User
    await manager.send_to_user(session_id, {
        "type": "SYSTEM",
        "content": "An agent has joined the chat."
    })
    
    # Notify Admins (to remove from queue)
    await manager.broadcast_to_all_admins({
        "type": "SESSION_ACCEPTED",
        "session_id": session_id,
        "admin_id": admin_id
    })
    
    return {"status": "success"}

CLOSE_REASONS = {"resolved", "follow_up", "escalated", "customer_left"}


@router.post("/close")
async def close_session(session_id: str, reason: Optional[str] = None, agent: dict = Depends(get_current_agent)):
    """An agent closes a session, with its outcome (kept in the audit log)."""
    if reason is not None and reason not in CLOSE_REASONS:
        raise HTTPException(status_code=400, detail=f"reason must be one of {sorted(CLOSE_REASONS)}")
    logger.info(f"AUDIT agent={agent.get('sub')} closed session={session_id} reason={reason or 'unspecified'}")
    await db.execute(
        "UPDATE sessions SET status = 'CLOSED', updated_at = NOW() WHERE session_id = $1",
        session_id
    )
    
    # Notify User with SESSION_ENDED event so client resets to AI mode
    await manager.send_to_user(session_id, {
        "type": "SESSION_ENDED",
        "content": "The chat has been closed by the agent."
    })
    
    # Disconnect User WS so onclose fires on client side
    await manager.disconnect_user(session_id)
    
    return {"status": "success"}

# --- WebSocket Endpoints ---

@ws_router.websocket("/ws/support/admin")
async def websocket_admin(websocket: WebSocket, token: Optional[str] = Query(None)):
    """WebSocket for Admins."""
    payload = await get_ws_token(websocket, token)
    if not payload:
        return # Connection closed in get_ws_token
    
    # Support staff only
    roles = payload.get("authorities", [])
    if not is_staff(payload):
        logger.error(f"WS Connection rejected: not support staff. Roles: {roles}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect_admin(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            # Handle admin messages
            msg_type = data.get("type")
            
            if msg_type == "SUBSCRIBE":
                session_id = data.get("session_id")
                if session_id:
                    await manager.subscribe_admin_to_session(session_id, websocket)
            
            elif msg_type == "MESSAGE":
                session_id = data.get("session_id")
                content = data.get("content")
                if session_id and content:
                    # Save to DB
                    await db.execute(
                        """
                        INSERT INTO chat_history (session_id, sender_id, sender_type, content, is_human)
                        VALUES ($1, $2, 'ADMIN', $3, TRUE)
                        """,
                        session_id, payload.get("sub", "admin"), content
                    )
                    # Forward to User
                    await manager.send_to_user(session_id, {
                        "type": "MESSAGE",
                        "sender": "agent",
                        "content": content
                    })
                    # Echo back to other admins subscribed (optional)
                    
    except WebSocketDisconnect:
        manager.disconnect_admin(websocket)
    except Exception as e:
        logger.error(f"Admin WS Error: {e}")
        manager.disconnect_admin(websocket)

@ws_router.websocket("/ws/support/user/{session_id}")
async def websocket_user(websocket: WebSocket, session_id: str, token: Optional[str] = Query(None)):
    """WebSocket for customers: the token (?token=) must belong to the customer who owns the session."""
    payload = await get_ws_token(websocket, token)
    if not payload:
        return
    user_id = customer_id(payload)
    if not await _session_owned_by(session_id, user_id):
        logger.warning(f"WS user connection rejected: session {session_id} does not belong to user {user_id}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect_user(session_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            content = data.get("content")
            
            if content:
                # Save to DB
                await db.execute(
                    """
                    INSERT INTO chat_history (session_id, sender_id, sender_type, content, is_human)
                    VALUES ($1, $2, 'USER', $3, FALSE)
                    """,
                    session_id, user_id, content
                )
                
                # Forward to Admins
                await manager.send_to_admins(session_id, {
                    "type": "MESSAGE",
                    "session_id": session_id,
                    "sender": "user",
                    "content": content
                })
                
    except WebSocketDisconnect:
        await manager.disconnect_user(session_id)
    except Exception as e:
        logger.error(f"User WS Error: {e}")
        await manager.disconnect_user(session_id)


# --- Agent workspace ---

@router.get("/summary")
async def get_summary(agent: dict = Depends(get_current_agent)):
    """Counts for the support console header."""
    rows = await db.fetch_all(
        "SELECT status, COUNT(*) AS n, "
        "COUNT(*) FILTER (WHERE updated_at >= date_trunc('day', NOW())) AS today "
        "FROM sessions GROUP BY status"
    )
    counts = {r["status"]: {"total": r["n"], "today": r["today"]} for r in rows}
    mine = await db.fetch_one(
        "SELECT COUNT(*) AS n FROM sessions WHERE status = 'HUMAN_SERVICING' AND admin_id = $1", agent.get("sub"))
    return {
        "queued": counts.get("QUEUED_FOR_HUMAN", {}).get("total", 0),
        "active": counts.get("HUMAN_SERVICING", {}).get("total", 0),
        "closed_today": counts.get("CLOSED", {}).get("today", 0),
        "mine": mine["n"] if mine else 0,
    }


@router.get("/sessions/{session_id}/customer")
async def get_customer_context(session_id: str, agent: dict = Depends(get_current_agent)):
    """The customer's holdings, for the agent who is serving this session.

    Least privilege: an agent sees a customer's account only while serving that customer's
    session (an admin may look at any session). Each lookup is logged for audit.
    """
    row = await db.fetch_one("SELECT user_id, status, admin_id FROM sessions WHERE session_id = $1", session_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    serving = row["status"] == "HUMAN_SERVICING" and row["admin_id"] == agent.get("sub")
    if not (serving or is_admin(agent)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Accept the session to see the customer's account")
    if not settings.ASSET_SERVICE_URL or not settings.INTERNAL_SERVICE_TOKEN:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Customer data is not configured")

    user_id = str(row["user_id"])
    logger.info(f"AUDIT agent={agent.get('sub')} viewed holdings of user={user_id} for session={session_id}")
    try:
        async with httpx.AsyncClient(base_url=settings.ASSET_SERVICE_URL, timeout=10) as client:
            resp = await client.get(f"/internal/asset/holdings/{user_id}",
                                    headers={"X-Internal-Token": settings.INTERNAL_SERVICE_TOKEN})
        resp.raise_for_status()
        holdings = resp.json()
    except Exception as e:
        logger.error(f"Customer context lookup failed for session {session_id}: {e}")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Could not load the customer's holdings")
    return {"session_id": session_id, "user_id": user_id, "holdings": holdings}
