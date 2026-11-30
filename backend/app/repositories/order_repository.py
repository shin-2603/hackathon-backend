# app/repositories/order_repository.py
from sqlalchemy.orm import Session, joinedload

from app.models.order import Order


def create(db: Session, order: Order) -> Order:
    db.add(order)
    db.flush()
    return order

def get_by_id_with_item(db: Session, order_id: int) -> Order | None:
    return (
        db.query(Order)
        .options(joinedload(Order.item))
        .filter(Order.id == order_id)
        .first()
    )



def get_by_buyer_uid(
    db: Session,
    buyer_uid: str,
    limit: int,
    offset: int,
) -> tuple[list[Order], int]:
    base_query = db.query(Order).filter(Order.buyer_uid == buyer_uid)
    total = base_query.count()

    orders = (
        base_query.options(joinedload(Order.item))
        .order_by(Order.created_at.desc(), Order.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return orders, total
