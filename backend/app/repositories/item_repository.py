# app/repositories/item_repository.py
from sqlalchemy.orm import Session, joinedload


from app.models.item import Item


def create(db: Session, item: Item) -> Item:
    db.add(item)
    db.flush()
    return item

def get_by_id_with_seller(db: Session, item_id: int) -> Item | None:
    return (
        db.query(Item)
        .options(joinedload(Item.seller))
        .filter(Item.id == item_id)
        .first()
    )