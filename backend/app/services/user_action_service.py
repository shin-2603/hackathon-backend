# app/services/user_action_service.py
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from sqlalchemy.orm import Session

from app.models.user_action import UserAction
from app.repositories import item_repository, user_action_repository, user_repository
from app.schemas.user_action import UserActionCreate

ACTION_WEIGHTS: dict[str, float] = {
    "view": 1.0,
}

VIEW_COOLDOWN_MINUTES = 10


class ActionUserNotFoundError(Exception):
    pass


class ActionItemNotFoundError(Exception):
    pass


@dataclass(frozen=True)
class RecordActionResult:
    recorded: bool
    reason: Literal["recorded", "cooldown", "self_item"]
    action: UserAction | None = None


def record_action(
    db: Session,
    user_uid: str,
    action_in: UserActionCreate,
) -> RecordActionResult:
    if user_repository.get_by_uid(db, user_uid) is None:
        raise ActionUserNotFoundError("User not found. Please register your profile first.")

    item = item_repository.get_by_id(db, action_in.item_id)
    if item is None or item.status == "deleted":
        raise ActionItemNotFoundError("Item not found")

    # 自分の出品商品の閲覧は記録せずスキップ
    if item.seller_uid == user_uid:
        return RecordActionResult(recorded=False, reason="self_item", action=None)

    # クールダウン期間内の重複閲覧は記録せずスキップ（DB時刻基準で判定）
    db_now = user_action_repository.get_db_now(db)
    since = db_now - timedelta(minutes=VIEW_COOLDOWN_MINUTES)
    if user_action_repository.exists_recent_action(
        db,
        user_uid=user_uid,
        item_id=item.id,
        action_type=action_in.action_type,
        since=since,
    ):
        return RecordActionResult(recorded=False, reason="cooldown", action=None)

    action = UserAction(
        user_uid=user_uid,
        item_id=item.id,
        action_type=action_in.action_type,
        weight=ACTION_WEIGHTS[action_in.action_type],
    )

    try:
        user_action_repository.create(db, action)
        db.commit()
        db.refresh(action)
        return RecordActionResult(recorded=True, reason="recorded", action=action)
    except Exception:
        db.rollback()
        raise