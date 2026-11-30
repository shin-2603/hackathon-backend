# app/routers/order_router.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import CurrentUser, get_current_user
from app.database import get_db
from app.schemas.order import OrderCreate, OrderResponse
from app.services import order_service
from app.services.order_service import (
    BuyerNotFoundError,
    ItemAlreadySoldError,
    OrderItemNotFoundError,
    SelfPurchaseError,
)

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    order_in: OrderCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return order_service.create_order(db, current_user.uid, order_in)
    except (BuyerNotFoundError, OrderItemNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except SelfPurchaseError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ItemAlreadySoldError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))