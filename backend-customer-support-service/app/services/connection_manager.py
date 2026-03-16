from fastapi import WebSocket
from typing import Dict, List
from loguru import logger
import json

class ConnectionManager:
    def __init__(self):
        # session_id -> WebSocket (User)
        self.user_connections: Dict[str, WebSocket] = {}
        # session_id -> List[WebSocket] (Admins subscribed to this session)
        self.admin_subscriptions: Dict[str, List[WebSocket]] = {}
        # Global admin connections (for queue updates)
        self.active_admins: List[WebSocket] = []

    async def connect_user(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        self.user_connections[session_id] = websocket
        logger.info(f"User connected: {session_id}")

    async def disconnect_user(self, session_id: str):
        if session_id in self.user_connections:
            try:
                await self.user_connections[session_id].close()
            except Exception:
                pass  # WebSocket may already be closed
            del self.user_connections[session_id]
            logger.info(f"User disconnected: {session_id}")

    async def connect_admin(self, websocket: WebSocket):
        await websocket.accept()
        self.active_admins.append(websocket)
        logger.info("Admin connected")

    def disconnect_admin(self, websocket: WebSocket):
        if websocket in self.active_admins:
            self.active_admins.remove(websocket)
        # Remove from all subscriptions
        for session_id, admins in self.admin_subscriptions.items():
            if websocket in admins:
                admins.remove(websocket)
        logger.info("Admin disconnected")

    async def subscribe_admin_to_session(self, session_id: str, websocket: WebSocket):
        if session_id not in self.admin_subscriptions:
            self.admin_subscriptions[session_id] = []
        if websocket not in self.admin_subscriptions[session_id]:
            self.admin_subscriptions[session_id].append(websocket)
            logger.info(f"Admin subscribed to session: {session_id}")

    async def send_to_user(self, session_id: str, message: dict):
        if session_id in self.user_connections:
            logger.info(f"Sending message to user {session_id}: {message}")
            await self.user_connections[session_id].send_json(message)
        else:
            logger.warning(f"User {session_id} not found in active connections. Available: {list(self.user_connections.keys())}")

    async def send_to_admins(self, session_id: str, message: dict):
        if session_id in self.admin_subscriptions:
            for connection in self.admin_subscriptions[session_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending to admin: {e}")

    async def broadcast_to_all_admins(self, message: dict):
        for connection in self.active_admins:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to admin: {e}")

manager = ConnectionManager()
