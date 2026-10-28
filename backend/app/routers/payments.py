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

from app.core.config import settings
from app.core.deps import require_role
from app.db.session import get_db
from app.models import Payment, PaymentStatus, User, UserRole
from app.schemas.order import OrderOut, SimulateIn, VerifyIn
from app.services import orders as order_service
from app.services import payments
from app.services.orders import METHOD_NAMES, OrderError

router = APIRouter(prefix="/payments", tags=["payments"])
log = logging.getLogger("reweave.payments")


def _payment_by_gateway_id(db: Session, gateway_order_id: str | None) -> Payment | None:
    if not gateway_order_id:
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
    if payment is None or payment.order.buyer_id != buyer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found.")

    if not payments.payment_signature_ok(body.razorpay_order_id, body.razorpay_payment_id, body.razorpay_signature):
        log.warning("Rejected payment signature for %s (order %s)", body.razorpay_order_id, payment.order_id)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "We couldn't verify this payment. You have not been charged twice; "
                                                         "if money left your account it will be refunded.")
    try:
        # the method (UPI/card) isn't in the Checkout response; the webhook fills it in
        order = order_service.mark_paid(db, payment, body.razorpay_payment_id, method=None,
                                        signature=body.razorpay_signature)
    except OrderError as exc:
        raise HTTPException(exc.status_code, exc.detail)
    return _order_out(db, order.id, buyer)


@router.post("/webhook")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    """Razorpay calls this directly. Always answer 2xx for events we've recorded or don't
    care about, otherwise Razorpay keeps retrying."""
    if not settings.razorpay_webhook_secret:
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

    payment = _payment_by_gateway_id(db, entity.get("order_id"))
    if payment is None:
        return {"status": "ignored"}

    if kind in ("payment.captured", "order.paid"):
        if entity.get("amount") != payment.amount_paise:
            log.error("Amount mismatch for %s: got %s, expected %s", payment.razorpay_order_id,
                      entity.get("amount"), payment.amount_paise)
            payment.raw_event = event
            db.commit()
            return {"status": "amount_mismatch"}
        method = METHOD_NAMES.get(entity.get("method"), entity.get("method"))
        try:
            order_service.mark_paid(db, payment, entity["id"], method=method, raw_event=event)
        except OrderError as exc:
            log.warning("Webhook for %s recorded with a problem: %s", payment.razorpay_order_id, exc.detail)
            return {"status": "recorded", "detail": exc.detail}
        return {"status": "paid"}

    if kind == "payment.failed":
        order_service.mark_failed(db, payment, raw_event=event)
        return {"status": "failed"}

    return {"status": "ignored"}


@router.post("/simulate", response_model=OrderOut)
def simulate_payment(
    body: SimulateIn,
    buyer: User = Depends(require_role(UserRole.buyer)),
    db: Session = Depends(get_db),
) -> OrderOut:
    if settings.razorpay_enabled:
        # behave as if the route didn't exist: a keyed deployment must never accept fake payments
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")
    try:
        order = order_service.get_order_for(db, body.order_id, buyer)
    except OrderError as exc:
        raise HTTPException(exc.status_code, exc.detail)
    if order.buyer_id != buyer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found.")

    if order.payment_status is not PaymentStatus.paid:
        payment = order_service.latest_payment(order)
        try:
            if body.outcome == "failure":
                order_service.mark_failed(db, payment)
            else:
                order_service.mark_paid(db, payment, payments.simulated_payment_id(), method="Simulated")
        except OrderError as exc:
            raise HTTPException(exc.status_code, exc.detail)
    return _order_out(db, order.id, buyer)
