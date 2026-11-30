# app/repositories/order_repository.py
from sqlalchemy.orm import Session

from app.models.order import Order


def create(db: Session, order: Order) -> Order:
    db.add(order)
    db.flush()
    return order