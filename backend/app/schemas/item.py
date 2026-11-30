# app/schemas/item.py
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from app.schemas.user import UserPublicResponse

class ItemCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    price: int = Field(..., ge=1)
    category: str = Field(..., min_length=1, max_length=50)
    item_condition: str = Field(..., min_length=1, max_length=30)
    brand: str | None = Field(default=None, max_length=100)
    size: str | None = Field(default=None, max_length=30)
    color: str | None = Field(default=None, max_length=30)
    shipping_payer: Literal["seller", "buyer"] = "seller"
    image_url: str | None = Field(default=None, max_length=500)


class ItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    seller_uid: str
    title: str
    description: str
    price: int
    category: str
    item_condition: str
    brand: str | None
    size: str | None
    color: str | None
    shipping_payer: str
    image_url: str | None
    status: str
    created_at: datetime
    updated_at: datetime

class ItemDetailResponse(ItemResponse):
    seller: UserPublicResponse