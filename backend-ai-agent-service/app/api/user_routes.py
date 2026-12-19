from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from psycopg_pool import AsyncConnectionPool # Import AsyncConnectionPool

from app.core.auth import Principal, get_end_user
from app.core.deps import get_db_pool
from app.services.user_session_service import get_user_sessions, UserSession as ServiceUserSession

router = APIRouter(tags=["User Sessions"])

# Define a Pydantic model for the API response
class UserSessionResponse(BaseModel):
    id: int
    user_id: str
    session_id: str
    title: Optional[str] = None
    created_at: datetime
    updated_at: datetime

@router.get("/users/{user_id}/sessions", response_model=List[UserSessionResponse], summary="Get all chat sessions for a user")
async def list_user_sessions(
    user_id: str, 
    limit: int = 20, 
    offset: int = 0, 
    db_pool: AsyncConnectionPool = Depends(get_db_pool),
    principal: Principal = Depends(get_end_user),
) -> List[UserSessionResponse]:
    """
    Retrieves the caller's own chat sessions. The user_id in the path must match the token.
    Supports pagination via limit and offset.
    """
    if user_id != principal.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot list another user's sessions")
    try:
        sessions = await get_user_sessions(db_pool, user_id, limit, offset)
        # Convert ServiceUserSession objects to UserSessionResponse Pydantic models
        return [UserSessionResponse(**session.to_dict()) for session in sessions]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve sessions for user {user_id}: {e}",
        )