# app/models/user_action.py
from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class UserAction(Base):
    __tablename__ = "user_actions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_uid = Column(String(128), ForeignKey("users.uid"), nullable=False)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False)
    action_type = Column(String(20), nullable=False)
    weight = Column(Float, nullable=False, default=1.0, server_default="1.0")
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (
        Index("idx_actions_user_recent", "user_uid", created_at.desc()),
        Index("idx_actions_item_type", "item_id", "action_type"),
        {
            "mysql_engine": "InnoDB",
            "mysql_charset": "utf8mb4",
        },
    )

    user = relationship("User", back_populates="actions")
    item = relationship("Item", back_populates="actions")