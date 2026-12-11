# app/routers/item_router.py
from fastapi import APIRouter, Depends, HTTPException, status, Query, File, UploadFile
from sqlalchemy.orm import Session
from typing import Literal
from app.auth import CurrentUser, get_current_user
from app.database import get_db
from app.schemas.item import ItemCreate, ItemResponse, ItemDetailResponse, ItemListResponse, ItemSearchParams, ItemUpdate
from app.schemas.item import ItemImageUploadResponse
from app.services import item_service
from app.services.item_service import SellerNotFoundError, ItemNotFoundError, InvalidSearchParamsError, ItemPermissionError, ItemNotEditableError, ItemNotDeletableError
from app.services.item_service import (
    ImageTooLargeError,
    ImageUploadError,
    InvalidImageTypeError,
)

router = APIRouter(prefix="/api/items", tags=["items"])


@router.get("", response_model=ItemListResponse)
def search_items(
    q: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=50),
    min_price: int | None = Query(default=None, ge=0),
    max_price: int | None = Query(default=None, ge=0),
    item_condition: str | None = Query(default=None, max_length=30),
    brand: str | None = Query(default=None, max_length=100),
    size: str | None = Query(default=None, max_length=30),
    color: str | None = Query(default=None, max_length=30),
    shipping_payer: Literal["seller", "buyer"] | None = Query(default=None),
    seller_uid: str | None = Query(default=None, max_length=128),
    item_status: Literal["on_sale", "sold", "all"] = Query(default="on_sale", alias="status"),
    sort: Literal["latest", "price_asc", "price_desc"] = Query(default="latest"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    params = ItemSearchParams(
        q=q,
        category=category,
        min_price=min_price,
        max_price=max_price,
        item_condition=item_condition,
        brand=brand,
        size=size,
        color=color,
        shipping_payer=shipping_payer,
        seller_uid=seller_uid,
        status=item_status,
        sort=sort,
        limit=limit,
        offset=offset,
    )
    try:
        return item_service.search_items(db, params)
    except InvalidSearchParamsError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))



@router.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(
    item_in: ItemCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return item_service.create_item(db, current_user.uid, item_in)
    except SellerNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post(
    "/image",
    response_model=ItemImageUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_item_image(
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(get_current_user),
):
    try:
        image_url = item_service.upload_item_image(file)
        return {"image_url": image_url}
    except InvalidImageTypeError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ImageTooLargeError as e:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(e))
    except ImageUploadError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))



@router.get("/{item_id}", response_model=ItemDetailResponse)
def get_item_detail(
    item_id: int,
    db: Session = Depends(get_db),
):
    try:
        return item_service.get_item_detail(db, item_id)
    except ItemNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.patch("/{item_id}", response_model=ItemResponse)
def update_item(
    item_id: int,
    item_in: ItemUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return item_service.update_item(db, item_id, current_user.uid, item_in)
    except ItemNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ItemPermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ItemNotEditableError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    item_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        item_service.delete_item(db, item_id, current_user.uid)
    except ItemNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ItemPermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ItemNotDeletableError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

