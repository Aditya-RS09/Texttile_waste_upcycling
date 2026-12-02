"""Buying a lot: reserve -> pay -> sold, with expiry. No HTTP in here; routers map OrderError.

    place_order()     atomic reserve (live -> reserved for N minutes), server-side amount,
                      gateway order (Razorpay or simulated), event "placed"
    mark_paid()       idempotent; order placed -> paid, lot -> sold, event "paid"
    mark_failed()     a failed attempt; the order stays placed so the buyer can retry
    release_expired_reservations()
                      lots whose hold ran out go back to `live`, their orders -> cancelled.
                      Called lazily at the start of browse / detail / order reads.

"0 false PAID" (PPT slide 15): nothing here marks an order paid unless the caller
has already verified a Razorpay signature, or the simulated mode is active.
"""

import logging
import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.attributes import set_committed_value

from app.core.config import settings
from app.models import (
    Listing,
    ListingStatus,
    Order,
    OrderEvent,
    OrderStatus,
    Payment,
    PaymentStatus,
    User,
    UserRole,
)
from app.schemas.order import OrderDetailOut, OrderEventOut, OrderOut, OrderPage, PartyOut
from app.services import payments
from app.services.money import order_amounts, paise_to_rupees
from app.services.notifications import notify, notify_admins, order_line, rupees
from app.services.order_rules import allowed_actions, contacts_visible, needs_refund
from app.services.storage import thumb_url_for

log = logging.getLogger("reweave.orders")

# Razorpay's method codes -> what the UI shows (matches orders.js: UPI / Card / Netbanking)
METHOD_NAMES = {"upi": "UPI", "card": "Card", "netbanking": "Netbanking", "wallet": "Wallet", "emi": "EMI"}


class OrderError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)  # stored as naive UTC


def _aware(dt: datetime | None) -> datetime | None:
    return dt.replace(tzinfo=timezone.utc) if dt else None


def _event(order: Order, status: OrderStatus, note: str, actor_id: int | None = None) -> None:
    order.events.append(OrderEvent(status=status, note=note, actor_id=actor_id, created_at=utcnow()))


# ---------------------------------------------------------------- reservations

def reserve_listing(db: Session, listing_id: int) -> bool:
    """The one place a lot is taken off the market. A single conditional UPDATE, so two
    buyers can't both win: the database lets exactly one change `live` to `reserved`."""
    result = db.execute(
        update(Listing)
        .where(Listing.id == listing_id, Listing.status == ListingStatus.live)
        .values(
            status=ListingStatus.reserved,
            reserved_until=utcnow() + timedelta(minutes=settings.reservation_minutes),
            updated_at=Listing.updated_at,
        )
    )
    return result.rowcount == 1


def release_expired_reservations(db: Session) -> int:
    now = utcnow()
    expired_ids = db.scalars(
        select(Listing.id).where(Listing.status == ListingStatus.reserved, Listing.reserved_until < now)
    ).all()
    released = 0
    for listing_id in expired_ids:
        # conditional again: if two requests race here, only one releases (and writes the event)
        won = db.execute(
            update(Listing)
            .where(Listing.id == listing_id, Listing.status == ListingStatus.reserved, Listing.reserved_until < now)
            .values(status=ListingStatus.live, reserved_until=None, updated_at=Listing.updated_at)
        ).rowcount
        if not won:
            continue
        released += 1
        for order in db.scalars(select(Order).where(
            Order.listing_id == listing_id, Order.status == OrderStatus.placed
        ).with_for_update().execution_options(populate_existing=True)):
            order.status = OrderStatus.cancelled
            order.payment_status = PaymentStatus.failed
            order.cancelled_at = now
            _event(order, OrderStatus.cancelled, "Payment not received in time, so the lot went back on sale")
            notify(db, order.buyer_id, "order", "⌛", f"{order.code} cancelled: payment not received in time",
                   f"{order.listing.title} went back on sale", "warn")
            notify(db, order.seller_id, "order", "↺", f"{order.listing.code} is back on sale",
                   f"The buyer didn't pay for {order.code} in time")
    if expired_ids:
        db.commit()
    return released


# ---------------------------------------------------------------- placing an order

def place_order(db: Session, buyer: User, listing_id: int) -> tuple[Order, Payment, bool]:
    """Returns (order, payment, resumed). `resumed` = the buyer's own unpaid order for this lot,
    re-opened instead of failing with "someone else is buying it"."""
    release_expired_reservations(db)

    listing = db.get(Listing, listing_id)
    if listing is None or listing.status in (ListingStatus.draft, ListingStatus.withdrawn):
        raise OrderError(404, "Listing not found.")

    existing = db.scalar(
        select(Order).where(
            Order.listing_id == listing_id, Order.buyer_id == buyer.id, Order.status == OrderStatus.placed
        )
    )
    if existing is not None:
        payment = latest_payment(existing) if existing.payments else None
        if payment is None or payment.razorpay_order_id.startswith("sim_order_") == settings.razorpay_enabled:
            raise OrderError(409, "This hold uses an earlier payment setup. Cancel it from My orders or wait for it to end, then try again.")
        return existing, payment, True

    if not reserve_listing(db, listing_id):
        raise OrderError(409, "Someone else just bought or is buying this lot.")
    db.refresh(listing)

    amount, fee, payout = order_amounts(listing.weight_kg, listing.price_per_kg_paise, settings.platform_fee_percent)
    order = Order(
        listing_id=listing.id,
        buyer_id=buyer.id,
        seller_id=listing.seller_id,
        weight_kg=listing.weight_kg,
        price_per_kg_paise=listing.price_per_kg_paise,
        amount_paise=amount,
        platform_fee_paise=fee,
        payout_paise=payout,
        status=OrderStatus.placed,
        payment_status=PaymentStatus.pending,
        placed_at=utcnow(),
    )
    db.add(order)
    db.flush()  # gives the order its id, needed for the gateway receipt
    _event(order, OrderStatus.placed, f"Order placed; lot held for {settings.reservation_minutes} minutes", buyer.id)
    notify(db, listing.seller_id, "order", "🛒", f"New order {order.code} for {listing.code}",
           f"{buyer.name} · awaiting payment")

    try:
        gateway_order_id = payments.create_gateway_order(
            amount, receipt=order.code, notes={"order": order.code, "listing": listing.code}
        )
    except payments.GatewayError as exc:
        db.rollback()  # undoes the reservation and the order in one go
        log.warning("Razorpay order create failed: %s", exc)
        raise OrderError(502, "The payment service is unavailable right now. Please try again in a minute.")

    payment = Payment(order_id=order.id, razorpay_order_id=gateway_order_id, amount_paise=amount,
                      status=PaymentStatus.pending)
    db.add(payment)
    db.commit()
    return order, payment, False


def latest_payment(order: Order) -> Payment:
    return max(order.payments, key=lambda p: p.id)


# ---------------------------------------------------------------- payment results

def lock_order(db: Session, order: Order) -> Order:
    # Match the lock order used by reservations and expiry: listing, then order, then payment.
    if db.get_bind().dialect.name == "sqlite":
        # SQLite ignores FOR UPDATE. A write acquires its transaction lock before the state read.
        db.execute(update(Listing).where(Listing.id == order.listing_id)
                   .values(updated_at=Listing.updated_at))
    else:
        db.scalar(select(Listing).where(Listing.id == order.listing_id).with_for_update()
                  .execution_options(populate_existing=True))
    order = db.scalar(select(Order).where(Order.id == order.id).with_for_update()
                      .execution_options(populate_existing=True))
    current_payments = db.scalars(select(Payment).where(Payment.order_id == order.id).with_for_update()
                                  .execution_options(populate_existing=True)).all()
    set_committed_value(order, "payments", current_payments)
    return order


def _lock_payment(db: Session, payment: Payment) -> tuple[Order, Payment]:
    order = lock_order(db, payment.order)
    return order, next(candidate for candidate in order.payments if candidate.id == payment.id)


def apply_gateway_payment(
    db: Session,
    payment: Payment,
    entity: dict,
    payment_id: str,
    *,
    signature: str | None = None,
    raw_event: dict | None = None,
) -> Order:
    if (not isinstance(entity, dict) or not isinstance(payment_id, str) or not payment_id
            or entity.get("id") != payment_id
            or entity.get("order_id") != payment.razorpay_order_id
            or entity.get("amount") != payment.amount_paise
            or entity.get("currency") != "INR"):
        raise OrderError(400, "The checked payment does not match the order.")

    state = entity.get("status")
    if state == "captured":
        method = METHOD_NAMES.get(entity.get("method"))
        return mark_paid(db, payment, payment_id, method, signature=signature, raw_event=raw_event)
    if state == "failed":
        return mark_failed(db, payment, raw_event=raw_event, payment_id=payment_id)
    if state in ("created", "authorized"):
        order, payment = _lock_payment(db, payment)
        if payment.status in (PaymentStatus.pending, PaymentStatus.failed) and (
            payment.razorpay_payment_id is None
            or (payment.razorpay_payment_id != payment_id and payment.status is PaymentStatus.failed)
        ):
            payment.status = PaymentStatus.pending
            payment.razorpay_payment_id = payment_id
        db.commit()
        return order
    raise OrderError(400, "Razorpay returned an unexpected payment status.")


def reconcile_gateway_payment(db: Session, order: Order) -> bool:
    payment = next((p for p in order.payments if p.status is PaymentStatus.pending
                    and p.razorpay_payment_id), None)
    if payment is None or not settings.razorpay_enabled:
        return False
    try:
        payment_id = payment.razorpay_payment_id
        entity = payments.fetch_gateway_payment(payment_id)
        apply_gateway_payment(db, payment, entity, payment_id)
    except (OrderError, payments.GatewayError) as exc:
        log.warning("Payment reconciliation for %s: %s", order.code, exc)
    return True


def mark_paid(
    db: Session,
    payment: Payment,
    payment_id: str,
    method: str | None,
    signature: str | None = None,
    raw_event: dict | None = None,
) -> Order:
    """Apply a verified capture or a simulated payment once."""
    order, payment = _lock_payment(db, payment)

    if payment.status in (PaymentStatus.paid, PaymentStatus.refunded):
        if payment.razorpay_payment_id != payment_id:
            raise OrderError(409, "This order is already paid.")
        # replay of the same payment (e.g. webhook after verify): fill in details, change nothing else
        if method and not order.method:
            order.method = payment.method = method
        if raw_event:
            payment.raw_event = raw_event
        db.commit()
        return order

    now = utcnow()
    payment.status = PaymentStatus.paid
    payment.razorpay_payment_id = payment_id
    payment.razorpay_signature = signature
    payment.method = method
    if raw_event:
        payment.raw_event = raw_event
    order.payment_status = PaymentStatus.paid
    order.method = method
    order.paid_at = now

    if order.status is OrderStatus.placed:
        # the lot is still reserved for this order (only one placed order per lot can exist)
        db.execute(
            update(Listing).where(Listing.id == order.listing_id)
            .values(status=ListingStatus.sold, reserved_until=None, updated_at=Listing.updated_at)
        )
        order.status = OrderStatus.paid
        _event(order, OrderStatus.paid, f"Payment received ({method or 'online'})", order.buyer_id)
        _notify_paid(db, order)

    elif order.status is OrderStatus.cancelled:
        # the hold expired before the money arrived; take the lot back if nobody else did
        won = db.execute(
            update(Listing).where(Listing.id == order.listing_id, Listing.status == ListingStatus.live)
            .values(status=ListingStatus.sold, reserved_until=None, updated_at=Listing.updated_at)
        ).rowcount
        if won:
            order.status = OrderStatus.paid
            order.cancelled_at = None
            _event(order, OrderStatus.paid, "Payment arrived after the hold expired; the lot was still available")
            _notify_paid(db, order)
        else:
            _event(order, OrderStatus.cancelled, "Paid after the lot was sold to someone else; refund needed")
            notify(db, order.buyer_id, "payment", "⚠", f"Your payment for {order.code} will be refunded",
                   "The lot sold before your payment arrived", "warn")
            notify_admins(db, "refund", "⚠", f"{order.code} needs a refund",
                          f"{order.buyer.name} · {rupees(order.amount_paise)}", "bad")
            db.commit()
            raise OrderError(409, "This lot was sold to someone else before your payment arrived. "
                                  "Your payment will be refunded.")
    db.commit()
    return order


def mark_failed(db: Session, payment: Payment, raw_event: dict | None = None,
                payment_id: str | None = None) -> Order:
    order, payment = _lock_payment(db, payment)
    if payment.status is PaymentStatus.pending and (
        payment.razorpay_payment_id is None or payment.razorpay_payment_id == payment_id
    ):
        payment.status = PaymentStatus.failed
        payment.razorpay_payment_id = payment_id
        if raw_event:
            payment.raw_event = raw_event
        if order.status is OrderStatus.placed:
            _event(order, OrderStatus.placed, "Payment attempt failed; the buyer can try again")
            notify(db, order.buyer_id, "payment", "⚠", f"Payment failed for {order.code}",
                   "You can try again before the hold ends", "warn")
    db.commit()
    return order


def _notify_paid(db: Session, order: Order) -> None:
    notify(db, order.seller_id, "payment", "💰", f"Payment received for {order.code}", order_line(order), "ok")
    notify(db, order.buyer_id, "payment", "💳", f"Payment of {rupees(order.amount_paise)} confirmed",
           f"{order.code} · {order.method or 'Online'}", "ok")


# ---------------------------------------------------------------- reading orders

def _load_options():
    return (
        selectinload(Order.listing).selectinload(Listing.photos),
        selectinload(Order.buyer),
        selectinload(Order.seller),
        selectinload(Order.payments),
        selectinload(Order.events),
    )


def get_order_for(db: Session, order_id: int, user: User) -> Order:
    """The order if `user` is its buyer, its seller or an admin; otherwise 404 (not 403,
    so order ids can't be probed)."""
    order = db.scalar(select(Order).options(*_load_options()).where(Order.id == order_id)
                      .execution_options(populate_existing=True))
    if order is None or (user.role is not UserRole.admin and user.id not in (order.buyer_id, order.seller_id)):
        raise OrderError(404, "Order not found.")
    return order


def list_orders_for(db: Session, user: User, status: OrderStatus | None, page: int, page_size: int) -> OrderPage:
    stmt = select(Order)
    if user.role is UserRole.buyer:
        stmt = stmt.where(Order.buyer_id == user.id)
    elif user.role is UserRole.seller:
        stmt = stmt.where(Order.seller_id == user.id)
    if status:
        stmt = stmt.where(Order.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    orders = db.scalars(
        stmt.options(*_load_options()).order_by(Order.placed_at.desc(), Order.id.desc())
        .limit(page_size).offset((page - 1) * page_size)
    ).all()
    return OrderPage(items=[to_order_out(o, user) for o in orders], total=total, page=page, page_size=page_size,
                     pages=max(1, math.ceil(total / page_size)))


def _party(user: User, show_contact: bool, pickup: bool = False) -> PartyOut:
    if not show_contact:
        return PartyOut(id=user.id, name=user.name, city=user.city)
    return PartyOut(id=user.id, name=user.name, city=user.city, phone=user.phone, email=user.email,
                    pickup_address=user.pickup_address if pickup else None)


def to_order_out(order: Order, viewer: User) -> OrderOut:
    """`viewer` decides what's revealed (contacts after payment) and which actions are offered."""
    show_contact = contacts_visible(order, viewer)
    listing = order.listing
    photo = next((p for p in listing.photos if p.is_primary), None)
    paid = next((p for p in order.payments if p.status is PaymentStatus.paid), None)
    return OrderOut(
        id=order.id,
        code=order.code,
        listing_id=listing.id,
        listing_code=listing.code,
        listing_title=listing.title,
        swatch=listing.swatch_hex,
        thumb_url=thumb_url_for(photo.url) if photo else None,
        weight_kg=float(order.weight_kg),
        price_per_kg=paise_to_rupees(order.price_per_kg_paise),
        amount=paise_to_rupees(order.amount_paise),
        platform_fee=paise_to_rupees(order.platform_fee_paise),
        payout=paise_to_rupees(order.payout_paise),
        buyer=_party(order.buyer, show_contact),
        factory=_party(order.seller, show_contact, pickup=True),
        status=order.status,
        payment=order.payment_status,
        payout_status=order.payout_status,
        method=order.method,
        razorpay_id=paid.razorpay_payment_id if paid else None,
        placed_on=order.placed_at.date().isoformat(),
        delivered_on=order.delivered_at.date().isoformat() if order.delivered_at else None,
        reserved_until=_aware(listing.reserved_until) if order.status is OrderStatus.placed else None,
        needs_refund=needs_refund(order),
        allowed_actions=allowed_actions(order, viewer),
    )


def to_order_detail(order: Order, viewer: User) -> OrderDetailOut:
    events = [OrderEventOut(status=e.status, note=e.note, at=_aware(e.created_at)) for e in order.events]
    return OrderDetailOut(**to_order_out(order, viewer).model_dump(), events=events)
