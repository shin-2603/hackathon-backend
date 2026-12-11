# app/schemas/item.py
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator
from app.schemas.user import UserPublicResponse


class ItemImageUploadResponse(BaseModel):
    image_url: str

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


class ItemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1)
    price: int | None = Field(default=None, ge=1)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    item_condition: str | None = Field(default=None, min_length=1, max_length=30)
    brand: str | None = Field(default=None, max_length=100)
    size: str | None = Field(default=None, max_length=30)
    color: str | None = Field(default=None, max_length=30)
    shipping_payer: Literal["seller", "buyer"] | None = None
    image_url: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "ItemUpdate":
        non_nullable = (
            "title",
            "description",
            "price",
            "category",
            "item_condition",
            "shipping_payer",
        )
        for field_name in non_nullable:
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self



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

class ItemSearchParams(BaseModel):
    q: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=50)
    min_price: int | None = Field(default=None, ge=0)
    max_price: int | None = Field(default=None, ge=0)
    item_condition: str | None = Field(default=None, max_length=30)
    brand: str | None = Field(default=None, max_length=100)
    size: str | None = Field(default=None, max_length=30)
    color: str | None = Field(default=None, max_length=30)
    shipping_payer: Literal["seller", "buyer"] | None = None
    seller_uid: str | None = Field(default=None, max_length=128)
    status: Literal["on_sale", "sold", "all"] = "on_sale"
    sort: Literal["latest", "price_asc", "price_desc"] = "latest"
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class ItemListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    items: list[ItemResponse]
    total: int
    limit: int
    offset: int

