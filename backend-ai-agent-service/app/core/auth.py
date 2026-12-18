"""Caller identity for the AI service.

The service verifies the platform access token itself instead of trusting an X-User-Id header
or a user_id parameter, so it stays safe when reached directly on port 8000, bypassing the gateway.
Tokens are issued by the Java user and admin services (HS256, shared JWT secret).
"""

from dataclasses import dataclass, field

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:
    username: str
    user_id: str | None  # None for admin tokens, which carry no end-user id
    authorities: frozenset[str] = field(default_factory=frozenset)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail=detail, headers={"WWW-Authenticate": "Bearer"})


def decode_access_token(token: str) -> Principal:
    if not settings.jwt_secret:
        # Fail closed: without a configured secret no token can be trusted.
        raise _unauthorized("Authentication is not configured")
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm],
                            options={"require": ["exp", "sub"]})
    except jwt.PyJWTError:
        raise _unauthorized("Invalid or expired token")
    if claims.get("type") == "refresh":
        raise _unauthorized("Refresh tokens cannot be used for API calls")
    user_id = claims.get("userId")
    return Principal(
        username=claims["sub"],
        user_id=str(user_id) if user_id is not None else None,
        authorities=frozenset(claims.get("authorities") or []),
    )


async def get_principal(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> Principal:
    if credentials is None:
        raise _unauthorized("Missing bearer token")
    return decode_access_token(credentials.credentials)


async def get_end_user(principal: Principal = Depends(get_principal)) -> Principal:
    """A logged-in end user (not an admin token): the only caller allowed to chat."""
    if principal.user_id is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="An end-user token is required")
    return principal


def require_authority(authority: str):
    """Dependency factory for admin operations, using the platform's permission names (for example rag:upload)."""
    async def check(principal: Principal = Depends(get_principal)) -> Principal:
        if authority not in principal.authorities:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail=f"Missing permission {authority}")
        return principal
    return check
