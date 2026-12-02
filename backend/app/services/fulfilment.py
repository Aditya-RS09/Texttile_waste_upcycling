"""Moving an order after payment: pickup, transit, delivery, cancel, refund.

    move(db, order, to, actor)
      1. order_rules.check_move()   -> 409 illegal move / 403 wrong person
      2. refunds go to the gateway FIRST; if Razorpay refuses, nothing changes (502)
      3. stamp the time, apply side effects (lot back on sale, payment status)
      4. timeline event + notifications for the other side, then one commit

Logistics are simulated (docs/decisions.md): the seller marks "picked up",
an admin plays the delivery partner for "in transit" and "delivered".
"""

import logging

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Listing, ListingStatus, Order, OrderStatus as S, PaymentStatus, User, UserRole
from app.services import payments
from app.services.impact import record_impact
from app.services.notifications import notify, order_line, rupees
from app.services.order_rules import check_move
from app.services.orders import OrderError, _event, lock_order, utcnow

log = logging.getLogger("reweave.fulfilment")

STAMP = {
    S.picked_up: "picked_up_at",
    S.in_transit: "in_transit_at",
    S.delivered: "delivered_at",
    S.cancelled: "cancelled_at",
    S.refunded: "refunded_at",
}
DEFAULT_NOTE = {
    S.picked_up: "Picked up from the factory",
    S.in_transit: "In transit with the delivery partner",
    S.delivered: "Delivered to the buyer",
    S.cancelled: "Cancelled before payment; the lot went back on sale",
    S.refunded: "Refunded to the buyer",
}


def move(db: Session, order: Order, to: S, actor: User, note: str | None = None) -> Order:
    order = lock_order(db, order)
    problem = check_move(order, to, actor)
    if problem:
        raise OrderError(*problem)

    came_from = order.status
    if to is S.refunded:
        _refund_at_gateway(db, order)  # may raise before anything is changed

    order.status = to
    setattr(order, STAMP[to], utcnow())

    relisted = False
    if to is S.cancelled:
        order.payment_status = PaymentStatus.failed
        relisted = _put_back_on_sale(db, order, only_if=ListingStatus.reserved)
    elif to is S.refunded:
        order.payment_status = PaymentStatus.refunded
        # refunded before pickup: the fabric never left the factory, so sell it again.
        # A "refund needed" order (late payment) never owned the lot, so leave the lot alone.
        if came_from is S.paid:
            relisted = _put_back_on_sale(db, order, only_if=ListingStatus.sold)
    elif to is S.delivered:
        record_impact(db, order)  # exactly one impact record per delivered order, same commit

    _event(order, to, note or DEFAULT_NOTE[to], actor.id)
    _notify(db, order, to, actor, relisted)
    db.commit()
    return order


def _refund_at_gateway(db: Session, order: Order) -> None:
    payment = next((p for p in order.payments if p.status is PaymentStatus.paid), None)
    if payment is None or not payment.razorpay_payment_id:
        raise OrderError(409, "No captured payment found to refund.")
    if not payment.razorpay_order_id.startswith(("sim_order_", "order_seed_")) and not settings.razorpay_enabled:
        raise OrderError(503, "Razorpay is not configured for this refund.")
    try:
        refund_id = payments.refund_payment(payment.razorpay_payment_id, order.amount_paise, receipt=order.code)
    except payments.GatewayError as exc:
        log.warning("Refund failed for %s: %s", order.code, exc)
        raise OrderError(502, "Razorpay couldn't process the refund right now. Nothing was changed; try again.")
    payment.status = PaymentStatus.refunded
    payment.razorpay_refund_id = refund_id


def _put_back_on_sale(db: Session, order: Order, only_if: ListingStatus) -> bool:
    return bool(db.execute(
        update(Listing)
        .where(Listing.id == order.listing_id, Listing.status == only_if)
        .values(status=ListingStatus.live, reserved_until=None, updated_at=Listing.updated_at)
    ).rowcount)


def _notify(db: Session, order: Order, to: S, actor: User, relisted: bool) -> None:
    buyer, seller, code = order.buyer_id, order.seller_id, order.code
    lot = order.listing
    if to is S.cancelled:
        notify(db, seller, "order", "↺", f"{code} was cancelled", f"{lot.code} is back on sale")
        if actor.role is UserRole.admin:
            notify(db, buyer, "order", "↺", f"{code} was cancelled by Reweave", lot.title, "warn")
    elif to is S.picked_up:
        notify(db, buyer, "delivery", "🚚", f"{code} picked up from {order.seller.name}", order_line(order))
        if actor.role is UserRole.admin:
            notify(db, seller, "delivery", "🚚", f"{code} picked up by the delivery partner", order_line(order))
    elif to is S.in_transit:
        notify(db, buyer, "delivery", "📦", f"{code} is on its way", order_line(order))
        notify(db, seller, "delivery", "🚚", f"{code} is in transit to {order.buyer.city}", lot.title)
    elif to is S.delivered:
        notify(db, buyer, "delivery", "✅", f"{code} delivered",
               f"{order.weight_kg.normalize():f} kg of fabric kept out of landfill", "ok")
        notify(db, seller, "payout", "✅", f"{code} delivered",
               f"Payout {rupees(order.payout_paise)} is ready to withdraw", "ok")
    elif to is S.refunded:
        notify(db, buyer, "payment", "↺", f"Refund of {rupees(order.amount_paise)} issued for {code}",
               "It goes back to your original payment method", "ok")
        notify(db, seller, "order", "↺", f"{code} was refunded",
               f"{lot.code} is back on sale" if relisted else lot.title, "warn")
