"""Order and payment shapes.

OrderOut mirrors one entry of flow/src/data/orders.js (same camelCase names:
listingTitle, swatch, weightKg, pricePerKg, amount, platformFee, payout,
buyer{...}, factory{...}, status, payment, method, razorpayId, placedOn,
deliveredOn) plus `code`, `listingCode`, `thumbUrl` and `reservedUntil`.
Amounts go out in rupees; Checkout.js gets `amountPaise`.
"""

from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models import OrderStatus, PaymentStatus, PayoutStatus
from app.schemas.base import CamelModel


class PartyOut(CamelModel):
    id: int
    name: str
    city: str
    # revealed to the other party only while the order is paid / moving (services/order_rules.py)
    phone: str | None = None
    email: str | None = None
    pickup_address: str | None = None  # the factory's; null for buyers


class OrderEventOut(CamelModel):
    status: OrderStatus
    note: str | None
    at: datetime  # UTC, with timezone


class OrderOut(CamelModel):
    id: int
    code: str  # "ORD-2291"
    listing_id: int
    listing_code: str
    listing_title: str
    swatch: str | None
    thumb_url: str | None
    weight_kg: float
    price_per_kg: float
    amount: float
    platform_fee: float
    payout: float
    buyer: PartyOut
    factory: PartyOut
    status: OrderStatus
    payment: PaymentStatus
    payout_status: PayoutStatus
    method: str | None
    razorpay_id: str | None  # gateway payment id once paid
    placed_on: str
    delivered_on: str | None
    reserved_until: datetime | None  # only while awaiting payment
    needs_refund: bool = False       # cancelled but money was taken; an admin must refund
    allowed_actions: list[OrderStatus] = []  # moves *this viewer* can make now -> the buttons to show


class StatusChangeIn(CamelModel):
    status: OrderStatus
    note: str | None = Field(None, max_length=255)


class OrderDetailOut(OrderOut):
    events: list[OrderEventOut]


class OrderPage(CamelModel):
    items: list[OrderOut]
    total: int
    page: int
    page_size: int
    pages: int


class PlaceOrderIn(CamelModel):
    listing_id: int


class Prefill(CamelModel):
    name: str
    email: str
    contact: str


class CheckoutOut(CamelModel):
    """Everything the web app needs to open Razorpay Checkout.js (or the simulated dialog)."""

    order: OrderOut
    mode: Literal["razorpay", "simulated"]
    gateway_order_id: str       # Checkout.js `order_id`
    key_id: str | None          # public Razorpay key id (never the secret); None when simulated
    amount_paise: int           # Checkout.js `amount`
    currency: str = "INR"
    reserved_until: datetime    # pay before this or the lot goes back on sale
    resumed: bool = False       # True when this re-opens your own unpaid order
    prefill: Prefill


class VerifyIn(CamelModel):
    """Exactly what Razorpay Checkout's success handler returns (snake_case or camelCase both accepted)."""

    razorpay_order_id: str = Field(max_length=64)
    razorpay_payment_id: str = Field(max_length=64)
    razorpay_signature: str = Field(max_length=256)


class SimulateIn(CamelModel):
    order_id: int
    outcome: Literal["success", "failure"] = "success"  # demo both paths without Razorpay
