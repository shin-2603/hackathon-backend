# app/services/recommendation_service.py
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from sqlalchemy.orm import Session

from app.ml import recommender
from app.ml.recommender import ScoredItem
from app.repositories import recommendation_repository

MAX_CANDIDATES = 500
ACTION_LOOKBACK_DAYS = 90
POPULARITY_LOOKBACK_DAYS = 7
MAX_USER_ACTIONS = 100


@dataclass(frozen=True)
class RecommendationResult:
    items: list[ScoredItem]
    strategy: Literal["personalized", "fallback_popular"]
    total: int
    limit: int


def get_recommendations(
    db: Session,
    user_uid: str | None,
    limit: int = 20,
) -> RecommendationResult:
    if limit < 1:
        raise ValueError("limit must be greater than or equal to 1")

    db_now = recommendation_repository.get_db_now(db)
    candidates = recommendation_repository.get_candidate_items(
        db,
        exclude_seller_uid=user_uid,
        max_candidates=MAX_CANDIDATES,
    )
    if not candidates:
        return RecommendationResult(
            items=[],
            strategy="fallback_popular",
            total=0,
            limit=limit,
        )

    popularity_since = db_now - timedelta(days=POPULARITY_LOOKBACK_DAYS)
    recent_view_counts = recommendation_repository.get_recent_view_counts(
        db,
        item_ids=[item.id for item in candidates],
        since=popularity_since,
    )

    user_actions = []
    if user_uid is not None:
        action_since = db_now - timedelta(days=ACTION_LOOKBACK_DAYS)
        user_actions = recommendation_repository.get_recent_user_actions_with_items(
            db,
            user_uid=user_uid,
            since=action_since,
            max_actions=MAX_USER_ACTIONS,
        )

    ranked_items, strategy = recommender.recommend_for_user(
        candidates=candidates,
        user_actions=user_actions,
        recent_view_counts=recent_view_counts,
        now=db_now,
        limit=limit,
    )

    return RecommendationResult(
        items=ranked_items,
        strategy=strategy,
        total=len(ranked_items),
        limit=limit,
    )