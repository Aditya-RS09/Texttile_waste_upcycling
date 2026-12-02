"""The order state machine as data: which moves exist and who may make them.

    placed ──► paid ──► picked_up ──► in_transit ──► delivered
      │          │
      ▼          ▼
  cancelled ─► refunded        (cancelled -> refunded only when money was taken:
                                a late payment for a lot someone else bought)

`paid` is never set through here; only a verified payment does that
(services/orders.py -> mark_paid). This module has no side effects, so the
order service, the fulfilment service and the API output can all use it.
"""

from app.models import Order, OrderStatus as S, PaymentStatus, User, UserRole as R

# (from, to) -> roles allowed to make the move
TRANSITIONS: dict[tuple[S, S], set[R]] = {
    (S.placed, S.cancelled): {R.buyer, R.admin},     # buyer changes their mind before paying
    (S.paid, S.picked_up): {R.seller, R.admin},      # seller hands the lot to the delivery partner
    (S.picked_up, S.in_transit): {R.admin},          # admin = the (simulated) delivery partner
    (S.in_transit, S.delivered): {R.admin},
    (S.paid, S.refunded): {R.admin},                 # e.g. the seller can't supply the lot
    (S.cancelled, S.refunded): {R.admin},            # "refund needed" (late payment)
}

# once paid, buyer and seller see each other's phone/email/pickup address;
# hidden again if the order is refunded or cancelled
CONTACT_VISIBLE = {S.paid, S.picked_up, S.in_transit, S.delivered}


def needs_refund(order: Order) -> bool:
    return order.status is S.cancelled and order.payment_status is PaymentStatus.paid


def payment_confirmation_pending(order: Order) -> bool:
    return any(p.status is PaymentStatus.pending and p.razorpay_payment_id for p in order.payments)


def check_move(order: Order, to: S, user: User) -> tuple[int, str] | None:
    """None if `user` may move `order` to `to`, else (http_status, reason)."""
    allowed_roles = TRANSITIONS.get((order.status, to))
    if allowed_roles is None:
        return 409, f"An order that is {order.status.value.replace('_', ' ')} can't be marked {to.value.replace('_', ' ')}."
    if (order.status, to) == (S.cancelled, S.refunded) and not needs_refund(order):
        return 409, "Nothing to refund: this order was never paid."
    if user.role not in allowed_roles:
        return 403, "Your account can't make this change."
    if user.role is R.seller and order.seller_id != user.id:
        return 403, "Only this order's seller can do that."
    if user.role is R.buyer and order.buyer_id != user.id:
        return 403, "Only this order's buyer can do that."
    if to is S.cancelled and payment_confirmation_pending(order):
        return 409, "This payment is being confirmed. Check the order again before cancelling."
    return None


def allowed_actions(order: Order, user: User) -> list[str]:
    """The moves this viewer can make right now, so the UI shows only buttons that work."""
    return [to.value for (frm, to) in TRANSITIONS if frm is order.status and check_move(order, to, user) is None]


def contacts_visible(order: Order, viewer: User) -> bool:
    return viewer.role is R.admin or order.status in CONTACT_VISIBLE
