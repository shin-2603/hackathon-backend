# app/repositories/user_repository.py
from typing import Any

from sqlalchemy.orm import Session

from app.models.user import User


def get_by_uid(db: Session, uid: str) -> User | None:
    return db.query(User).filter(User.uid == uid).first()


def get_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def create(db: Session, user: User) -> User:
    db.add(user)
    db.flush()
    return user


def update(db: Session, user: User, update_data: dict[str, Any]) -> User:
    for field, value in update_data.items():
        setattr(user, field, value)
    db.flush()
    return user