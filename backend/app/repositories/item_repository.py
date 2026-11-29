# app/repositories/item_repository.py
from sqlalchemy.orm import Session

from app.models.item import Item


def create(db: Session, item: Item) -> Item:
    db.add(item)
    db.flush()
    return item