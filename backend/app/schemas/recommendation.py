# app/schemas/recommendation.py
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.item import ItemResponse


class RecommendedItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item: ItemResponse
    score: float


class RecommendationListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[RecommendedItemResponse]
    strategy: Literal["personalized", "fallback_popular"]
    total: int
    limit: int