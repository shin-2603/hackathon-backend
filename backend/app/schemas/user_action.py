# app/schemas/user_action.py
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class UserActionCreate(BaseModel):
    item_id: int = Field(..., ge=1)
    action_type: Literal["view"] = "view"


class UserActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_uid: str
    item_id: int
    action_type: str
    weight: float
    created_at: datetime


class UserActionRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    recorded: bool
    reason: Literal["recorded", "cooldown", "self_item"]
    action: UserActionResponse | None = None