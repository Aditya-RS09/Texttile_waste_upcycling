"""Payments: the only ways an order becomes paid.

    POST /api/payments/verify     buyer  Razorpay Checkout success handler -> signature check
    POST /api/payments/webhook    none   Razorpay server-to-server events  -> signature check
    POST /api/payments/simulate   buyer  dev/demo only; 404 whenever Razorpay keys are set

A wrong signature gets a 400 and changes nothing: the order stays `placed`
(PPT slide 15: "0 false PAID, including a tampered callback").
"""

import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.deps import require_role
from app.db.session import get_db
from app.models import OrderStatus, Payment, PaymentStatus, User, UserRole
from app.schemas.order import OrderOut, SimulateIn, VerifyIn
from app.services import orders as order_service
from app.services import payments
from app.services.orders import OrderError

router = APIRouter(prefix="/payments", tags=["payments"])
log = logging.getLogger("reweave.payments")


def _payment_by_gateway_id(db: Session, gateway_order_id: str | None) -> Payment | None:
    if not isinstance(gateway_order_id, str) or not gateway_order_id:
        return None
    return db.scalar(select(Payment).where(Payment.razorpay_order_id == gateway_order_id))


def _order_out(db: Session, order_id: int, user: User) -> OrderOut:
    return order_service.to_order_out(order_service.get_order_for(db, order_id, user), user)


@router.post("/verify", response_model=OrderOut)
def verify_payment(
    body: VerifyIn,
    buyer: User = Depends(require_role(UserRole.buyer)),
    db: Session = Depends(get_db),
) -> OrderOut:
    if not settings.razorpay_enabled:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Payments are simulated on this server; use /api/payments/simulate.")

    payment = _payment_by_gateway_id(db, body.razorpay_order_id)
    if (payment is None or payment.order.buyer_id != buyer.id
            or payment.razorpay_order_id.startswith(("sim_order_", "order_seed_"))):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found.")

    if not payments.payment_signature_ok(payment.razorpay_order_id, body.razorpay_payment_id, body.razorpay_signature):
        log.warning("Rejected payment signature for %s (order %s)", body.razorpay_order_id, payment.order_id)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "We couldn't verify this payment. Check your order for the latest status.")
    try:
        entity = payments.fetch_gateway_payment(body.razorpay_payment_id)
        order = order_service.apply_gateway_payment(
            db, payment, entity, body.razorpay_payment_id, signature=body.razorpay_signature,
        )
    except payments.GatewayError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Payment confirmation is temporarily unavailable.")
    except OrderError as exc:
        raise HTTPException(exc.status_code, exc.detail)
    return _order_out(db, order.id, buyer)


@router.post("/webhook")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    """Razorpay calls this directly. Always answer 2xx for events we've recorded or don't
    care about, otherwise Razorpay keeps retrying."""
    if not settings.razorpay_enabled:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Webhook not configured.")

    raw = await request.body()  # the signature covers these exact bytes, so read them before parsing
    if not payments.webhook_signature_ok(raw, request.headers.get("X-Razorpay-Signature")):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid signature.")

    try:
        event = json.loads(raw)
        kind = event["event"]
        entity = event["payload"]["payment"]["entity"]
    except (ValueError, KeyError, TypeError):
        return {"status": "ignored"}  # signed by Razorpay, but not a payment event we handle

    return await run_in_threadpool(_record_webhook, db, kind, entity, event)


def _record_webhook(db: Session, kind: str, entity: dict, event: dict) -> dict:
    if not isinstance(kind, str) or not isinstance(entity, dict):
        return {"status": "ignored"}
    event_status = {
        "payment.authorized": "authorized", "payment.captured": "captured",
        "order.paid": "captured", "payment.failed": "failed",
    }.get(kind)
    if not event_status or entity.get("status") != event_status:
        return {"status": "ignored"}
    payment = _payment_by_gateway_id(db, entity.get("order_id"))
    if payment is None or payment.razorpay_order_id.startswith(("sim_order_", "order_seed_")):
        return {"status": "ignored"}

    try:
        order_service.apply_gateway_payment(db, payment, entity, entity.get("id"), raw_event=event)
    except OrderError as exc:
        log.warning("Razorpay webhook for %s: %s", payment.razorpay_order_id, exc.detail)
        return {"status": "mismatch" if exc.status_code == 400 else "recorded"}
    return {"status": "paid" if event_status == "captured" else event_status}


@router.post("/simulate", response_model=OrderOut)
def simulate_payment(
    body: SimulateIn,
    buyer: User = Depends(require_role(UserRole.buyer)),
    db: Session = Depends(get_db),
) -> OrderOut:
    if settings.razorpay_enabled:
        # behave as if the route didn't exist: a keyed deployment must never accept fake payments
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")
    order_service.release_expired_reservations(db)
    try:
        order = order_service.get_order_for(db, body.order_id, buyer)
    except OrderError as exc:
        raise HTTPException(exc.status_code, exc.detail)
    if order.buyer_id != buyer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found.")

    # Demo outcomes arrive on demand, so they must still have an active hold.
    order = order_service.lock_order(db, order)
    payment = order_service.latest_payment(order) if order.payments else None
    if payment is None or not payment.razorpay_order_id.startswith("sim_order_"):
        raise HTTPException(status.HTTP_409_CONFLICT, "This order cannot use simulated payment.")
    if order.payment_status is PaymentStatus.paid and order.status is not OrderStatus.cancelled:
        return _order_out(db, order.id, buyer)

    reserved_until = order.listing.reserved_until
    if order.status is not OrderStatus.placed or reserved_until is None or reserved_until <= order_service.utcnow():
        raise HTTPException(status.HTTP_409_CONFLICT, "This demo payment hold has ended. Open the listing to start a new order.")
    try:
        if body.outcome == "failure":
            order_service.mark_failed(db, payment)
        else:
            order_service.mark_paid(db, payment, payments.simulated_payment_id(), method="Simulated")
    except OrderError as exc:
        raise HTTPException(exc.status_code, exc.detail)
    return _order_out(db, order.id, buyer)
