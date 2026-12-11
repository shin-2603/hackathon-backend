# app/services/item_service.py
from sqlalchemy.orm import Session
from dataclasses import dataclass
from app.models.item import Item
from app.repositories import item_repository, user_repository
from app.schemas.item import ItemCreate, ItemSearchParams, ItemUpdate
from app.storage import gcs
import uuid
from fastapi import UploadFile

from app import storage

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

class InvalidImageTypeError(Exception):
    pass


class ImageTooLargeError(Exception):
    pass


class ImageUploadError(Exception):
    pass


def _matches_magic_bytes(content_type: str, data: bytes) -> bool:
    if content_type == "image/jpeg":
        return data.startswith(b"\xff\xd8\xff")
    if content_type == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


def upload_item_image(file: UploadFile) -> str:
    content_type = file.content_type or ""
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise InvalidImageTypeError("Only JPEG, PNG, and WebP images are allowed")

    # メモリ過消費を防ぐため上限 + 1 バイトだけ読み込む
    data = file.file.read(MAX_IMAGE_SIZE_BYTES + 1)
    if not data:
        raise InvalidImageTypeError("Uploaded image file is empty")
    if len(data) > MAX_IMAGE_SIZE_BYTES:
        raise ImageTooLargeError("Image size must be 5MB or less")

    if not _matches_magic_bytes(content_type, data):
        raise InvalidImageTypeError("File content does not match the declared image format")

    ext = ALLOWED_IMAGE_TYPES[content_type]
    object_path = f"items/{uuid.uuid4().hex}{ext}"

    try:
        return storage.upload_bytes(object_path=object_path, data=data, content_type=content_type)
    except Exception as e:
        raise ImageUploadError("Failed to upload image to storage") from e
        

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