"""Who may use the support service.

- Support staff (agents): admin tokens with ROLE_ADMIN, ROLE_SUPPORT or the support:chat permission.
  They see the queue, take sessions and chat with customers.
- Customers: user tokens (they carry a userId claim). A customer may read and join only the support
  sessions of their own conversations; the session's user_id must match the token.

Tokens are issued by the Java user and admin services (HS256, shared secret). Refresh tokens are
never accepted for API calls.
"""
from typing import Optional

from fastapi import Depends, HTTPException, Query, WebSocket, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from loguru import logger

from app.core.config import settings

security = HTTPBearer()

STAFF_AUTHORITIES = frozenset({"ROLE_ADMIN", "ROLE_SUPPORT", "support:chat"})


def verify_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if payload.get("type") == "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh tokens cannot be used for API calls")
    return payload


def is_staff(payload: dict) -> bool:
    return bool(STAFF_AUTHORITIES.intersection(payload.get("authorities") or []))


def is_admin(payload: dict) -> bool:
    return "ROLE_ADMIN" in (payload.get("authorities") or [])


def customer_id(payload: dict) -> Optional[str]:
    """The end-user id in a customer token; None for staff tokens."""
    uid = payload.get("userId")
    return str(uid) if uid is not None else None


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    return verify_token(credentials.credentials)


async def get_current_agent(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = verify_token(credentials.credentials)
    if not is_staff(payload):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions")
    return payload


# Kept for callers that still import the old name.
get_current_admin = get_current_agent


async def get_current_customer(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = verify_token(credentials.credentials)
    if customer_id(payload) is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="A customer token is required")
    return payload


async def get_ws_token(websocket: WebSocket, token: Optional[str] = Query(None)):
    """Verifies the token passed as ?token= on a WebSocket; closes the socket and returns None if invalid."""
    if token is None:
        logger.error("WS Connection rejected: No token provided")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as e:
        logger.error(f"WS Token Validation Error: {e}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
    if payload.get("type") == "refresh":
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
    return payload
