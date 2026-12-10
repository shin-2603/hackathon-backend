# app/routers/recommendation_router.py
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.auth import CurrentUser, get_current_user_optional
from app.database import get_db
from app.schemas.recommendation import RecommendationListResponse
from app.services import recommendation_service

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationListResponse)
def get_recommendations(
    limit: int = Query(default=20, ge=1, le=50),
    current_user: CurrentUser | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    try:
        result = recommendation_service.get_recommendations(
            db,
            user_uid=current_user.uid if current_user is not None else None,
            limit=limit,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return {
        "items": [{"item": scored.item, "score": scored.score} for scored in result.items],
        "strategy": result.strategy,
        "total": result.total,
        "limit": result.limit,
    }