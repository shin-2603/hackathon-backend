# app/services/item_service.py
from sqlalchemy.orm import Session

from app.models.item import Item
from app.repositories import item_repository, user_repository
from app.schemas.item import ItemCreate


class SellerNotFoundError(Exception):
    pass

class ItemNotFoundError(Exception):
    pass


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