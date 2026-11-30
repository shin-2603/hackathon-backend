# app/routers/user_action_router.py
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.auth import CurrentUser, get_current_user
from app.database import get_db
from app.schemas.user_action import UserActionCreate, UserActionRecordResponse
from app.services import user_action_service
from app.services.user_action_service import (
    ActionItemNotFoundError,
    ActionUserNotFoundError,
)

router = APIRouter(prefix="/api/actions", tags=["actions"])


@router.post(
    "",
    response_model=UserActionRecordResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_action(
    action_in: UserActionCreate,
    response: Response,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        result = user_action_service.record_action(db, current_user.uid, action_in)
    except (ActionUserNotFoundError, ActionItemNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    if not result.recorded:
        response.status_code = status.HTTP_200_OK

    return {
        "recorded": result.recorded,
        "reason": result.reason,
        "action": result.action,
    }