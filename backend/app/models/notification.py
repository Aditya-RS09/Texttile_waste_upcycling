from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Notification(Base):
    """Feeds the 🔔 count and the "Recent activity" cards.
    Same shape as SELLER_ACTIVITY / BUYER_ACTIVITY in flow/src/data/dashboard.js."""

    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_unread", "user_id", "is_read"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(30))  # payment, pickup, ai, match, ...
    icon: Mapped[str] = mapped_column(String(8))
    text: Mapped[str] = mapped_column(String(255))
    meta: Mapped[str | None] = mapped_column(String(255))
    tone: Mapped[str] = mapped_column(String(10), default="")  # '', ok, warn, bad
    is_read: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
