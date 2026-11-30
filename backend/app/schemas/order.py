# app/schemas/order.py
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from app.schemas.item import ItemResponse

class OrderCreate(BaseModel):
    item_id: int = Field(..., ge=1)


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    buyer_uid: str
    price_at_purchase: int
    created_at: datetime

class OrderDetailResponse(OrderResponse):
    item: ItemResponse


class OrderListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    items: list[OrderDetailResponse]
    total: int
    limit: int
    offset: int