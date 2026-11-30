# app/repositories/item_repository.py
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from typing import Any
from app.models.item import Item
from app.schemas.item import ItemSearchParams


def create(db: Session, item: Item) -> Item:
    db.add(item)
    db.flush()
    return item

def get_by_id(db: Session, item_id: int) -> Item | None:
    return db.query(Item).filter(Item.id == item_id).first()

def get_by_id_for_update(db: Session, item_id: int) -> Item | None:
    return (
        db.query(Item)
        .filter(Item.id == item_id)
        .with_for_update()
        .first()
    )

def get_by_id_with_seller(db: Session, item_id: int) -> Item | None:
    return (
        db.query(Item)
        .options(joinedload(Item.seller))
        .filter(Item.id == item_id)
        .first()
    )

def update(db: Session, item: Item, update_data: dict[str, Any]) -> Item:
    for field, value in update_data.items():
        setattr(item, field, value)
    db.flush()
    return item

def soft_delete(db: Session, item: Item) -> Item:
    item.status = "deleted"
    db.flush()
    return item
    

def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search(db: Session, params: ItemSearchParams) -> tuple[list[Item], int]:
    query = db.query(Item).filter(Item.status != "deleted")

    if params.status != "all":
        query = query.filter(Item.status == params.status)

    if params.q:
        pattern = f"%{_escape_like(params.q)}%"
        query = query.filter(
            or_(
                Item.title.ilike(pattern, escape="\\"),
                Item.description.ilike(pattern, escape="\\"),
            )
        )

    if params.category is not None:
        query = query.filter(Item.category == params.category)
    if params.min_price is not None:
        query = query.filter(Item.price >= params.min_price)
    if params.max_price is not None:
        query = query.filter(Item.price <= params.max_price)
    if params.item_condition is not None:
        query = query.filter(Item.item_condition == params.item_condition)
    if params.brand is not None:
        query = query.filter(Item.brand == params.brand)
    if params.size is not None:
        query = query.filter(Item.size == params.size)
    if params.color is not None:
        query = query.filter(Item.color == params.color)
    if params.shipping_payer is not None:
        query = query.filter(Item.shipping_payer == params.shipping_payer)
    if params.seller_uid is not None:
        query = query.filter(Item.seller_uid == params.seller_uid)

    total = query.count()

    if params.sort == "price_asc":
        query = query.order_by(Item.price.asc(), Item.id.desc())
    elif params.sort == "price_desc":
        query = query.order_by(Item.price.desc(), Item.id.desc())
    else:
        query = query.order_by(Item.created_at.desc(), Item.id.desc())

    items = query.offset(params.offset).limit(params.limit).all()
    return items, total