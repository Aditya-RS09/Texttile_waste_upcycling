from datetime import datetime
from decimal import Decimal

from sqlalchemy import JSON, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import OrderStatus, PaymentStatus, PayoutStatus, db_enum
from app.models.listing import Listing
from app.models.mixins import TimestampMixin
from app.models.user import User


class Order(TimestampMixin, Base):
    """A buyer purchasing one whole lot. Shown as "ORD-<id>" in the UI.

    Allowed status moves (enforce these in the orders router):
        placed -> paid -> picked_up -> in_transit -> delivered
        placed -> cancelled          paid -> refunded
    """

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    # copied from the listing at purchase time, so later edits don't change the order
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    price_per_kg_paise: Mapped[int]
    amount_paise: Mapped[int]          # what the buyer pays
    platform_fee_paise: Mapped[int]    # settings.platform_fee_percent of amount
    payout_paise: Mapped[int]          # amount - fee, owed to the seller

    status: Mapped[OrderStatus] = mapped_column(
        db_enum(OrderStatus, "order_status"), default=OrderStatus.placed, index=True
    )
    payment_status: Mapped[PaymentStatus] = mapped_column(
        db_enum(PaymentStatus, "payment_status"), default=PaymentStatus.pending
    )
    payout_status: Mapped[PayoutStatus] = mapped_column(
        db_enum(PayoutStatus, "payout_status"), default=PayoutStatus.pending
    )
    method: Mapped[str | None] = mapped_column(String(20))  # UPI / Card / Netbanking

    placed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    paid_at: Mapped[datetime | None] = mapped_column(DateTime)
    picked_up_at: Mapped[datetime | None] = mapped_column(DateTime)
    in_transit_at: Mapped[datetime | None] = mapped_column(DateTime)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime)
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime)
    payout_settled_at: Mapped[datetime | None] = mapped_column(DateTime)  # simulated withdraw

    listing: Mapped[Listing] = relationship()
    buyer: Mapped[User] = relationship(foreign_keys=[buyer_id])
    seller: Mapped[User] = relationship(foreign_keys=[seller_id])
    payments: Mapped[list["Payment"]] = relationship(back_populates="order")
    events: Mapped[list["OrderEvent"]] = relationship(
        back_populates="order", order_by="OrderEvent.id"
    )

    @property
    def code(self) -> str:
        return f"ORD-{self.id}"


class Payment(TimestampMixin, Base):
    """One Razorpay order/payment attempt. Only the server marks it paid,
    after checking the signature (verify endpoint) or the webhook."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    razorpay_order_id: Mapped[str] = mapped_column(String(64), unique=True)
    razorpay_payment_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    razorpay_signature: Mapped[str | None] = mapped_column(String(256))
    amount_paise: Mapped[int]
    status: Mapped[PaymentStatus] = mapped_column(
        db_enum(PaymentStatus, "payment_status"), default=PaymentStatus.pending
    )
    method: Mapped[str | None] = mapped_column(String(20))
    raw_event: Mapped[dict | None] = mapped_column(JSON)  # last webhook payload, for debugging
    razorpay_refund_id: Mapped[str | None] = mapped_column(String(64))  # rfnd_... (or sim_rfnd_...)

    order: Mapped[Order] = relationship(back_populates="payments")


class OrderEvent(Base):
    """Every status change: the order timeline, audit trail and activity-feed source."""

    __tablename__ = "order_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    status: Mapped[OrderStatus] = mapped_column(db_enum(OrderStatus, "order_status"))
    note: Mapped[str | None] = mapped_column(String(255))
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    order: Mapped[Order] = relationship(back_populates="events")
