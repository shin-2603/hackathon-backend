# app/services/order_service.py
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.user_action import UserAction
from app.repositories import (
    item_repository,
    order_repository,
    user_action_repository,
    user_repository,
)
from app.schemas.order import OrderCreate


class BuyerNotFoundError(Exception):
    pass


class OrderItemNotFoundError(Exception):
    pass


class SelfPurchaseError(Exception):
    pass


class ItemAlreadySoldError(Exception):
    pass


def create_order(db: Session, buyer_uid: str, order_in: OrderCreate) -> Order:
    try:
        if user_repository.get_by_uid(db, buyer_uid) is None:
            raise BuyerNotFoundError("Buyer user not found. Please register your profile first.")

        item = item_repository.get_by_id_for_update(db, order_in.item_id)
        if item is None or item.status == "deleted":
            raise OrderItemNotFoundError("Item not found")

        if item.seller_uid == buyer_uid:
            raise SelfPurchaseError("You cannot purchase your own item")

        if item.status != "on_sale":
            raise ItemAlreadySoldError("This item is already sold")

        item_repository.update(db, item, {"status": "sold"})

        order = Order(
            item_id=item.id,
            buyer_uid=buyer_uid,
            price_at_purchase=item.price,
        )
        order_repository.create(db, order)

        purchase_action = UserAction(
            user_uid=buyer_uid,
            item_id=item.id,
            action_type="purchase",
            weight=5.0,
        )
        user_action_repository.create(db, purchase_action)

        db.commit()
        db.refresh(order)
        return order
    except IntegrityError:
        db.rollback()
        raise ItemAlreadySoldError("This item is already sold")
    except Exception:
        db.rollback()
        raise