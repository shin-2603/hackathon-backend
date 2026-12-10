# app/repositories/recommendation_repository.py
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.item import Item
from app.models.user_action import UserAction


def get_db_now(db: Session) -> datetime:
    now = db.query(func.now()).scalar()
    if isinstance(now, str):
        return datetime.fromisoformat(now)
    return now


def get_candidate_items(
    db: Session,
    exclude_seller_uid: str | None,
    max_candidates: int = 500,
) -> list[Item]:
    query = db.query(Item).filter(Item.status == "on_sale")
    if exclude_seller_uid is not None:
        query = query.filter(Item.seller_uid != exclude_seller_uid)

    return (
        query.order_by(Item.created_at.desc(), Item.id.desc())
        .limit(max_candidates)
        .all()
    )


def get_recent_user_actions_with_items(
    db: Session,
    user_uid: str,
    since: datetime,
    max_actions: int = 100,
) -> list[UserAction]:
    return (
        db.query(UserAction)
        .options(joinedload(UserAction.item))
        .filter(
            UserAction.user_uid == user_uid,
            UserAction.created_at >= since,
        )
        .order_by(UserAction.created_at.desc(), UserAction.id.desc())
        .limit(max_actions)
        .all()
    )


def get_recent_view_counts(
    db: Session,
    item_ids: list[int],
    since: datetime,
) -> dict[int, int]:
    if not item_ids:
        return {}

    rows = (
        db.query(UserAction.item_id, func.count(UserAction.id))
        .filter(
            UserAction.item_id.in_(item_ids),
            UserAction.action_type == "view",
            UserAction.created_at >= since,
        )
        .group_by(UserAction.item_id)
        .all()
    )
    return {item_id: int(count) for item_id, count in rows}