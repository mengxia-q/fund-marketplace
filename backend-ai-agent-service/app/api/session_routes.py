from fastapi import APIRouter, Depends, HTTPException, status
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel

from app.core.auth import Principal, get_end_user
from app.core.deps import get_db_pool
from app.services import user_session_service

router = APIRouter(tags=["User Sessions"])


class UpdateSessionTitleRequest(BaseModel):
    title: str


@router.put("/sessions/{session_id}/title", status_code=status.HTTP_200_OK)
async def update_session_title(
    session_id: str,
    request: UpdateSessionTitleRequest,
    db_pool: AsyncConnectionPool = Depends(get_db_pool),
    principal: Principal = Depends(get_end_user),
):
    """Updates the title of a session owned by the caller."""
    updated_session = await user_session_service.update_session_title(
        db_pool, session_id, request.title, user_id=principal.user_id
    )
    if not updated_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session with ID '{session_id}' not found.",
        )
    return {"message": "Session title updated successfully."}


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: str,
    db_pool: AsyncConnectionPool = Depends(get_db_pool),
    principal: Principal = Depends(get_end_user),
):
    """Deletes a session owned by the caller, and its messages. Any user_id in the body is ignored."""
    was_deleted = await user_session_service.delete_user_session(
        db_pool, session_id, principal.user_id
    )
    if not was_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session with ID '{session_id}' not found or user does not have permission.",
        )
    # No content is returned on successful deletion, as per HTTP 204.
