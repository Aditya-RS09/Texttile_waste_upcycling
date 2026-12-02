"""After payment: pickup -> transit -> delivered, cancel, refund, and who sees contact details.

Lot 1041 belongs to factory@reweave.in (AT Garments, +91 98400 11223); buyer@reweave.in is
Kalaa Bags (+91 99000 77881, Bengaluru). Payments are simulated unless a test switches
Razorpay on."""

import hashlib
import hmac
import itertools
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.core.config import settings
from app.models import Listing, Notification, OrderEvent, Payment, User
from app.services import payments
from app.services.orders import utcnow
from tests.conftest import auth_header

BUYER, OTHER_BUYER = "buyer@reweave.in", "tinythreads@reweave.in"
SELLER, OTHER_SELLER = "factory@reweave.in", "shakti@reweave.in"
ADMIN = "admin@reweave.in"


@pytest.fixture(autouse=True)
def simulated(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_key_id", None)
    monkeypatch.setattr(settings, "razorpay_key_secret", None)


def _buy(client, token, listing_id=1041):
    res = client.post("/api/orders", json={"listingId": listing_id}, headers=auth_header(token))
    assert res.status_code in (200, 201), res.text
    return res.json()


def _paid_order(client, seeded) -> int:
    order_id = _buy(client, seeded[BUYER])["order"]["id"]
    res = client.post("/api/payments/simulate", json={"orderId": order_id}, headers=auth_header(seeded[BUYER]))
    assert res.json()["status"] == "paid"
    return order_id


def _move(client, token, order_id, status, note=None):
    return client.patch(f"/api/orders/{order_id}/status", json={"status": status, "note": note},
                        headers=auth_header(token))


def _get(client, token, order_id):
    return client.get(f"/api/orders/{order_id}", headers=auth_header(token)).json()


def _inbox(client, token):
    return [n["text"] for n in client.get("/api/notifications", headers=auth_header(token)).json()["items"]]


# ------------------------------------------------------------------ the happy path

def test_full_journey_to_delivered(client, seeded):
    order_id = _paid_order(client, seeded)
    assert _get(client, seeded[BUYER], order_id)["allowedActions"] == []
    assert _get(client, seeded[SELLER], order_id)["allowedActions"] == ["picked_up"]
    assert _get(client, seeded[ADMIN], order_id)["allowedActions"] == ["picked_up", "refunded"]

    res = _move(client, seeded[SELLER], order_id, "picked_up")
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "picked_up"
    assert f"ORD-{order_id} picked up from AT Garments" in _inbox(client, seeded[BUYER])
    assert _get(client, seeded[ADMIN], order_id)["allowedActions"] == ["in_transit"]

    assert _move(client, seeded[ADMIN], order_id, "in_transit", note="Shiprocket AWB 123").status_code == 200
    assert f"ORD-{order_id} is on its way" in _inbox(client, seeded[BUYER])
    assert f"ORD-{order_id} is in transit to Bengaluru" in _inbox(client, seeded[SELLER])

    done = _move(client, seeded[ADMIN], order_id, "delivered").json()
    assert done["status"] == "delivered" and done["deliveredOn"] == utcnow().date().isoformat()
    assert [e["status"] for e in done["events"]] == ["placed", "paid", "picked_up", "in_transit", "delivered"]
    assert done["events"][3]["note"] == "Shiprocket AWB 123"
    assert done["allowedActions"] == []

    seller_items = client.get("/api/notifications", headers=auth_header(seeded[SELLER])).json()["items"]
    delivered = next(n for n in seller_items if n["text"] == f"ORD-{order_id} delivered")
    assert delivered["meta"] == "Payout ₹2,315.62 is ready to withdraw" and delivered["tone"] == "ok"


def test_every_move_writes_one_event(client, seeded, db_session):
    order_id = _paid_order(client, seeded)
    count = lambda: db_session.scalar(select(func.count()).select_from(OrderEvent).where(OrderEvent.order_id == order_id))
    for actor, status in [(SELLER, "picked_up"), (ADMIN, "in_transit"), (ADMIN, "delivered")]:
        before = count()
        _move(client, seeded[actor], order_id, status)
        assert count() == before + 1


# ------------------------------------------------------------------ rules

@pytest.mark.parametrize("status", ["delivered", "in_transit", "paid", "placed", "cancelled"])
def test_illegal_jumps_from_paid_are_409(client, seeded, status):
    order_id = _paid_order(client, seeded)
    assert _move(client, seeded[ADMIN], order_id, status).status_code == 409


def test_unpaid_orders_cant_be_shipped_and_delivered_orders_cant_be_undone(client, seeded):
    unpaid = _buy(client, seeded[BUYER])["order"]["id"]
    assert _move(client, seeded[SELLER], unpaid, "picked_up").status_code == 409

    assert _move(client, seeded[ADMIN], 2291, "refunded").status_code == 409     # seeded, already delivered
    assert _move(client, seeded[ADMIN], 2291, "cancelled").status_code == 409


def test_wrong_person_gets_403_and_strangers_404(client, seeded):
    order_id = _paid_order(client, seeded)
    assert _move(client, seeded[BUYER], order_id, "picked_up").status_code == 403
    assert _move(client, seeded[SELLER], order_id, "refunded").status_code == 403
    _move(client, seeded[SELLER], order_id, "picked_up")
    assert _move(client, seeded[SELLER], order_id, "in_transit").status_code == 403
    assert _move(client, seeded[OTHER_SELLER], order_id, "in_transit").status_code == 404   # not their order
    assert _move(client, seeded[OTHER_BUYER], order_id, "cancelled").status_code == 404


# ------------------------------------------------------------------ cancel

def test_buyer_cancels_before_paying(client, seeded):
    order_id = _buy(client, seeded[BUYER])["order"]["id"]
    assert _get(client, seeded[BUYER], order_id)["allowedActions"] == ["cancelled"]

    res = _move(client, seeded[BUYER], order_id, "cancelled").json()
    assert (res["status"], res["payment"]) == ("cancelled", "failed")
    assert client.get("/api/listings/1041", headers=auth_header(seeded[BUYER])).json()["status"] == "live"
    assert f"ORD-{order_id} was cancelled" in _inbox(client, seeded[SELLER])


# ------------------------------------------------------------------ refunds

def test_admin_refund_puts_the_lot_back_on_sale(client, seeded, db_session):
    order_id = _paid_order(client, seeded)
    res = _move(client, seeded[ADMIN], order_id, "refunded", note="Seller couldn't supply the lot").json()
    assert (res["status"], res["payment"]) == ("refunded", "refunded")

    payment = db_session.scalar(select(Payment).where(Payment.order_id == order_id))
    assert payment.status.value == "refunded" and payment.razorpay_refund_id.startswith("sim_rfnd_")
    assert client.get("/api/listings/1041", headers=auth_header(seeded[BUYER])).json()["status"] == "live"
    assert f"Refund of ₹2,437.50 issued for ORD-{order_id}" in _inbox(client, seeded[BUYER])
    assert f"ORD-{order_id} was refunded" in _inbox(client, seeded[SELLER])


@pytest.fixture
def razorpay_mode(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_key_id", "rzp_test_K")
    monkeypatch.setattr(settings, "razorpay_key_secret", "secret")
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "webhook-secret")
    counter = itertools.count(1)
    monkeypatch.setattr(payments, "create_gateway_order", lambda amount, receipt, notes: f"order_T{next(counter)}")


def _razorpay_pay(client, token, checkout, payment_id, monkeypatch):
    oid = checkout["gatewayOrderId"]
    monkeypatch.setattr(payments, "fetch_gateway_payment", lambda pid: {
        "id": pid, "order_id": oid, "amount": checkout["amountPaise"],
        "currency": "INR", "status": "captured",
    })
    sig = hmac.new(b"secret", f"{oid}|{payment_id}".encode(), hashlib.sha256).hexdigest()
    return client.post("/api/payments/verify", headers=auth_header(token), json={
        "razorpay_order_id": oid, "razorpay_payment_id": payment_id, "razorpay_signature": sig})


def test_refund_goes_through_razorpay_when_keyed(client, seeded, razorpay_mode, monkeypatch, db_session):
    calls = []
    monkeypatch.setattr(payments, "refund_payment",
                        lambda pid, amount, receipt: calls.append((pid, amount, receipt)) or "rfnd_ABC")
    checkout = _buy(client, seeded[BUYER])
    _razorpay_pay(client, seeded[BUYER], checkout, "pay_REAL1", monkeypatch)

    assert _move(client, seeded[ADMIN], checkout["order"]["id"], "refunded").status_code == 200
    assert calls == [("pay_REAL1", 243750, checkout["order"]["code"])]
    assert db_session.scalar(select(Payment.razorpay_refund_id).where(Payment.order_id == checkout["order"]["id"])) == "rfnd_ABC"


def test_refund_failure_changes_nothing(client, seeded, razorpay_mode, monkeypatch):
    def boom(*args, **kwargs):
        raise payments.GatewayError("Razorpay down")
    monkeypatch.setattr(payments, "refund_payment", boom)
    checkout = _buy(client, seeded[BUYER])
    _razorpay_pay(client, seeded[BUYER], checkout, "pay_REAL2", monkeypatch)
    events_before = len(_get(client, seeded[ADMIN], checkout["order"]["id"])["events"])

    assert _move(client, seeded[ADMIN], checkout["order"]["id"], "refunded").status_code == 502
    order = _get(client, seeded[ADMIN], checkout["order"]["id"])
    assert (order["status"], order["payment"], len(order["events"])) == ("paid", "paid", events_before)


def test_refund_needed_after_late_payment(client, seeded, razorpay_mode, db_session, monkeypatch):
    monkeypatch.setattr(payments, "refund_payment", lambda pid, amount, receipt: "rfnd_LATE")
    first = _buy(client, seeded[BUYER])
    db_session.get(Listing, 1041).reserved_until = utcnow() - timedelta(minutes=1)
    db_session.commit()
    second = _buy(client, seeded[OTHER_BUYER])
    _razorpay_pay(client, seeded[OTHER_BUYER], second, "pay_WINNER", monkeypatch)
    assert _razorpay_pay(client, seeded[BUYER], first, "pay_LATE", monkeypatch).status_code == 409

    first_id = first["order"]["id"]
    assert f"ORD-{first_id} needs a refund" in _inbox(client, seeded[ADMIN])
    order = _get(client, seeded[ADMIN], first_id)
    assert order["needsRefund"] is True and order["allowedActions"] == ["refunded"]

    assert _move(client, seeded[ADMIN], first_id, "refunded").json()["status"] == "refunded"
    assert client.get("/api/listings/1041", headers=auth_header(seeded[BUYER])).json()["status"] == "sold"  # still the winner's


def test_nothing_to_refund_on_a_never_paid_cancellation(client, seeded):
    order_id = _buy(client, seeded[BUYER])["order"]["id"]
    _move(client, seeded[BUYER], order_id, "cancelled")
    assert _move(client, seeded[ADMIN], order_id, "refunded").status_code == 409


# ------------------------------------------------------------------ contact details

def test_contacts_are_revealed_only_after_payment(client, seeded, db_session):
    seller = db_session.scalar(select(User).where(User.email == SELLER))
    seller.pickup_address = "Plot 12, SIDCO Estate, Tiruppur"
    db_session.commit()

    order_id = _buy(client, seeded[BUYER])["order"]["id"]
    before = _get(client, seeded[BUYER], order_id)
    assert before["factory"]["phone"] is None and before["factory"]["pickupAddress"] is None
    assert _get(client, seeded[SELLER], order_id)["buyer"]["phone"] is None
    assert _get(client, seeded[ADMIN], order_id)["buyer"]["phone"] == "+91 99000 77881"   # admins always see

    client.post("/api/payments/simulate", json={"orderId": order_id}, headers=auth_header(seeded[BUYER]))
    after = _get(client, seeded[BUYER], order_id)
    assert after["factory"]["phone"] == "+91 98400 11223"
    assert after["factory"]["pickupAddress"] == "Plot 12, SIDCO Estate, Tiruppur"
    assert _get(client, seeded[SELLER], order_id)["buyer"]["phone"] == "+91 99000 77881"
    assert _get(client, seeded[SELLER], order_id)["buyer"]["pickupAddress"] is None       # buyers have none

    _move(client, seeded[ADMIN], order_id, "refunded")
    assert _get(client, seeded[BUYER], order_id)["factory"]["phone"] is None              # hidden again
