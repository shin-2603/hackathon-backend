# app/services/item_service.py
from sqlalchemy.orm import Session
from dataclasses import dataclass
from app.models.item import Item
from app.repositories import item_repository, user_repository
from app.schemas.item import ItemCreate, ItemSearchParams, ItemUpdate
from app.storage import gcs

class SellerNotFoundError(Exception):
    pass

class ItemNotFoundError(Exception):
    pass

class InvalidSearchParamsError(Exception):
    pass

class ItemPermissionError(Exception):
    pass

class ItemNotEditableError(Exception):
    pass

class ItemNotDeletableError(Exception):
    pass

class InvalidImageError(Exception):
    pass

ALLOWED_IMAGE_TYPES: dict[str, str] = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5MB

def upload_item_image(
    file_bytes: bytes,
    content_type: str | None,
    user_uid: str,
) -> str:
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise InvalidImageError("Only JPEG, PNG, and WebP images are supported")

    if len(file_bytes) == 0:
        raise InvalidImageError("Uploaded file is empty")

    if len(file_bytes) > MAX_IMAGE_SIZE_BYTES:
        raise InvalidImageError("Image size must be 5MB or less")

    extension = ALLOWED_IMAGE_TYPES[content_type]
    return gcs.upload_item_image(
        file_bytes=file_bytes,
        content_type=content_type,
        extension=extension,
        user_uid=user_uid,
    )

@dataclass(frozen=True)
class ItemSearchResult:
    items: list[Item]
    total: int
    limit: int
    offset: int

def create_item(db: Session, seller_uid: str, item_in: ItemCreate) -> Item:
    if user_repository.get_by_uid(db, seller_uid) is None:
        raise SellerNotFoundError("Seller user not found. Please register your profile first.")

    item = Item(
        seller_uid=seller_uid,
        title=item_in.title,
        description=item_in.description,
        price=item_in.price,
        category=item_in.category,
        item_condition=item_in.item_condition,
        brand=item_in.brand,
        size=item_in.size,
        color=item_in.color,
        shipping_payer=item_in.shipping_payer,
        image_url=item_in.image_url,
        status="on_sale",
    )

    try:
        item_repository.create(db, item)
        db.commit()
        db.refresh(item)
        return item
    except Exception:
        db.rollback()
        raise


def get_item_detail(db: Session, item_id: int) -> Item:
    item = item_repository.get_by_id_with_seller(db, item_id)
    if item is None or item.status == "deleted":
        raise ItemNotFoundError("Item not found")
    return item

def search_items(db: Session, params: ItemSearchParams) -> ItemSearchResult:
    if (
        params.min_price is not None
        and params.max_price is not None
        and params.min_price > params.max_price
    ):
        raise InvalidSearchParamsError("min_price must be less than or equal to max_price")

    normalized_q = params.q.strip() if params.q is not None else None
    normalized_params = params.model_copy(
        update={"q": normalized_q if normalized_q else None}
    )

    items, total = item_repository.search(db, normalized_params)
    return ItemSearchResult(
        items=items,
        total=total,
        limit=normalized_params.limit,
        offset=normalized_params.offset,
    )

def update_item(
    db: Session,
    item_id: int,
    seller_uid: str,
    item_in: ItemUpdate,
) -> Item:
    item = item_repository.get_by_id(db, item_id)
    if item is None or item.status == "deleted":
        raise ItemNotFoundError("Item not found")

    if item.seller_uid != seller_uid:
        raise ItemPermissionError("You do not have permission to edit this item")

    if item.status != "on_sale":
        raise ItemNotEditableError("Only items currently on sale can be edited")

    update_data = item_in.model_dump(exclude_unset=True)
    if not update_data:
        return item

    try:
        item_repository.update(db, item, update_data)
        db.commit()
        db.refresh(item)
        return item
    except Exception:
        db.rollback()
        raise

def delete_item(
    db: Session,
    item_id: int,
    seller_uid: str,
) -> None:
    try:
        item = item_repository.get_by_id_for_update(db, item_id)
        if item is None or item.status == "deleted":
            raise ItemNotFoundError("Item not found")

        if item.seller_uid != seller_uid:
            raise ItemPermissionError("You do not have permission to delete this item")

        if item.status != "on_sale":
            raise ItemNotDeletableError("Only items currently on sale can be deleted")

        item_repository.soft_delete(db, item)
        db.commit()
    except Exception:
        db.rollback()
        raise