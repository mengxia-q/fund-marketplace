from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status, Query
from typing import List, Optional
from app.core.security import get_current_admin, get_ws_token
from app.db.database import db
from app.services.connection_manager import manager
from loguru import logger
import json

router = APIRouter()
ws_router = APIRouter()

# --- HTTP Endpoints ---

@router.get("/queue", dependencies=[Depends(get_current_admin)])
async def get_queue():
    """List sessions waiting for human support."""
    query = """
        SELECT session_id, user_id, status, created_at, updated_at 
        FROM sessions 
        WHERE status = 'QUEUED_FOR_HUMAN' 
        ORDER BY updated_at ASC
    """
    rows = await db.fetch_all(query)
    return [dict(row) for row in rows]

@router.get("/active", dependencies=[Depends(get_current_admin)])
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

@router.get("/history/{session_id}", dependencies=[Depends(get_current_admin)])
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

@router.get("/history/user/{session_id}")
async def get_user_history(session_id: str):
    """Get support chat history for a session (user-accessible, no admin auth required)."""
    query_support = """
        SELECT sender_type, content, created_at, is_human 
        FROM chat_history 
        WHERE session_id = $1 
        ORDER BY created_at ASC
    """
    rows = await db.fetch_all(query_support, session_id)
    return [dict(row) for row in rows]

@router.post("/accept", dependencies=[Depends(get_current_admin)])
async def accept_session(session_id: str, admin: dict = Depends(get_current_admin)):
    """Admin accepts a session."""
    # admin_id = admin.get("sub") # Assuming 'sub' is the admin ID
    # For now, we'll just use 'admin' as ID if not present
    admin_id = admin.get("sub", "admin")
    
    # Update session status
    await db.execute(
        "UPDATE sessions SET status = 'HUMAN_SERVICING', admin_id = $1, updated_at = NOW() WHERE session_id = $2",
        admin_id, session_id
    )
    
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

@router.post("/close", dependencies=[Depends(get_current_admin)])
async def close_session(session_id: str):
    """Admin closes a session."""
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
    
    # Verify admin role again just in case
    roles = payload.get("authorities", [])
    if "ROLE_ADMIN" not in roles:
        logger.error(f"WS Connection rejected: Missing ROLE_ADMIN. Roles: {roles}")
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
async def websocket_user(websocket: WebSocket, session_id: str):
    """WebSocket for Users."""
    # For users, we might not strictly enforce JWT here if the session is already established via Handoff
    # But ideally, we should validate the user. For now, we'll allow open connection for simplicity 
    # as per the plan (User <-> Human: WebSocket).
    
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
                    session_id, session_id, content # Using session_id as sender_id for now if user_id not avail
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
