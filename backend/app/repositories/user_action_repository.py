# app/repositories/user_action_repository.py
from sqlalchemy.orm import Session

from app.models.user_action import UserAction
from datetime import datetime

from sqlalchemy import func





def create(db: Session, action: UserAction) -> UserAction:
    db.add(action)
    db.flush()
    return action


def get_db_now(db: Session) -> datetime:
    now = db.query(func.now()).scalar()
    if isinstance(now, str):
        return datetime.fromisoformat(now)
    return now


def exists_recent_action(
    db: Session,
    user_uid: str,
    item_id: int,
    action_type: str,
    since: datetime,
) -> bool:
    existing_id = (
        db.query(UserAction.id)
        .filter(
            UserAction.user_uid == user_uid,
            UserAction.created_at >= since,
            UserAction.item_id == item_id,
            UserAction.action_type == action_type,
        )
        .first()
    )
    return existing_id is not None