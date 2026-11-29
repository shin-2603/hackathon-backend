# app/models/order.py
from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False, unique=True)
    buyer_uid = Column(String(128), ForeignKey("users.uid"), nullable=False)
    price_at_purchase = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (
        Index("idx_orders_buyer", "buyer_uid", created_at.desc()),
        {
            "mysql_engine": "InnoDB",
            "mysql_charset": "utf8mb4",
        },
    )

    item = relationship("Item", back_populates="order")
    buyer = relationship("User", back_populates="orders")