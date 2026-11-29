# app/services/user_service.py
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories import user_repository
from app.schemas.user import UserCreate, UserUpdate


class UserNotFoundError(Exception):
    pass


class UserAlreadyExistsError(Exception):
    pass


def register_user(db: Session, uid: str, user_in: UserCreate) -> User:
    if user_repository.get_by_uid(db, uid) is not None:
        raise UserAlreadyExistsError("User with this UID already exists")

    if user_repository.get_by_email(db, user_in.email) is not None:
        raise UserAlreadyExistsError("Email is already in use")

    user = User(
        uid=uid,
        email=user_in.email,
        display_name=user_in.display_name,
        bio=user_in.bio,
        avatar_url=user_in.avatar_url,
    )

    try:
        user_repository.create(db, user)
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError:
        db.rollback()
        raise UserAlreadyExistsError("User already exists")
    except Exception:
        db.rollback()
        raise


def get_user_by_uid(db: Session, uid: str) -> User:
    user = user_repository.get_by_uid(db, uid)
    if user is None:
        raise UserNotFoundError("User not found")
    return user


def update_user(db: Session, uid: str, user_in: UserUpdate) -> User:
    user = user_repository.get_by_uid(db, uid)
    if user is None:
        raise UserNotFoundError("User not found")

    update_data = user_in.model_dump(exclude_unset=True)
    if not update_data:
        return user

    try:
        user_repository.update(db, user, update_data)
        db.commit()
        db.refresh(user)
        return user
    except Exception:
        db.rollback()
        raise