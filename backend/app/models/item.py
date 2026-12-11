# app/models/item.py
from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    seller_uid = Column(String(128), ForeignKey("users.uid"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    price = Column(Integer, nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    item_condition = Column(String(30), nullable=False, index=True)
    brand = Column(String(100), nullable=True, index=True)
    size = Column(String(30), nullable=True, index=True)
    color = Column(String(30), nullable=True, index=True)
    shipping_payer = Column(String(20), nullable=False, default="seller", server_default="seller")
    image_url = Column(String(500), nullable=True)
    status = Column(String(20), nullable=False, default="on_sale", server_default="on_sale", index=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        Index("idx_items_search_main", "status", "category", "price"),
        Index("idx_items_latest", "status", created_at.desc()),
        {
            "mysql_engine": "InnoDB",
            "mysql_charset": "utf8mb4",
        },
    )

    seller = relationship("User", back_populates="items")
    order = relationship("Order", back_populates="item", uselist=False)
    actions = relationship("UserAction", back_populates="item")
    