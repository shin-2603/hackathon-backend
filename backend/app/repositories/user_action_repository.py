# app/repositories/user_action_repository.py
from sqlalchemy.orm import Session

from app.models.user_action import UserAction


def create(db: Session, action: UserAction) -> UserAction:
    db.add(action)
    db.flush()
    return action