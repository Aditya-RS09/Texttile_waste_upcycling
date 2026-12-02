"""Every way an order can become paid, and every way it must NOT.

Razorpay mode is switched on with fake test keys and a stubbed order-create call,
so nothing touches the network. Signatures are computed exactly as Razorpay does."""

import hashlib
import hmac
import itertools
import json
from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.models import Listing, Order, OrderStatus
from app.services import payments
from app.services.orders import utcnow
from tests.conftest import auth_header

BUYER = "buyer@reweave.in"
OTHER_BUYER = "tinythreads@reweave.in"
KEY_SECRET = "test_key_secret"
WEBHOOK_SECRET = "test_webhook_secret"


def _sign(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def _buy(client, token, listing_id=1041):
    res = client.post("/api/orders", json={"listingId": listing_id}, headers=auth_header(token))
    assert res.status_code in (200, 201), res.text
    return res.json()


def _order(client, token, order_id):
    return client.get(f"/api/orders/{order_id}", headers=auth_header(token)).json()


@pytest.fixture
def simulated(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_key_id", None)
    monkeypatch.setattr(settings, "razorpay_key_secret", None)
    monkeypatch.setattr(settings, "razorpay_webhook_secret", None)


@pytest.fixture
def razorpay_mode(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_key_id", "rzp_test_PUBLICKEY")
    monkeypatch.setattr(settings, "razorpay_key_secret", KEY_SECRET)
    monkeypatch.setattr(settings, "razorpay_webhook_secret", WEBHOOK_SECRET)
    counter = itertools.count(1)
    monkeypatch.setattr(payments, "create_gateway_order", lambda amount, receipt, notes: f"order_TEST{next(counter)}")
    gateway = {}
    monkeypatch.setattr(payments, "fetch_gateway_payment", lambda payment_id: gateway[payment_id])
    return gateway


# ------------------------------------------------------------------ simulated mode

def test_simulated_payment_marks_paid_and_sells_the_lot(client, seeded, simulated, monkeypatch):
    def unexpected_gateway_call():
        pytest.fail("A no-key payment must not contact Razorpay")

    monkeypatch.setattr(payments, "_client", unexpected_gateway_call)
    checkout = _buy(client, seeded[BUYER])
    assert checkout["mode"] == "simulated" and checkout["keyId"] is None
    assert checkout["gatewayOrderId"].startswith("sim_order_")
    res = client.post("/api/payments/simulate", json={"orderId": checkout["order"]["id"]},
                      headers=auth_header(seeded[BUYER]))
    assert res.status_code == 200, res.text
    order = res.json()
    assert (order["status"], order["payment"], order["method"]) == ("paid", "paid", "Simulated")
    assert order["razorpayId"].startswith("sim_pay_")

    lot = client.get("/api/listings/1041", headers=auth_header(seeded[BUYER])).json()
    assert lot["status"] == "sold"
    again = client.post("/api/payments/simulate", json={"orderId": order["id"]}, headers=auth_header(seeded[BUYER]))
    assert again.json()["razorpayId"] == order["razorpayId"]            # idempotent
    detail = _order(client, seeded[BUYER], order["id"])
    assert [event["status"] for event in detail["events"]].count("paid") == 1


def test_simulated_failure_then_retry(client, seeded, simulated):
    order_id = _buy(client, seeded[BUYER])["order"]["id"]
    failed = client.post("/api/payments/simulate", json={"orderId": order_id, "outcome": "failure"},
                         headers=auth_header(seeded[BUYER])).json()
    assert (failed["status"], failed["payment"]) == ("placed", "pending")  # can still pay
    paid = client.post("/api/payments/simulate", json={"orderId": order_id}, headers=auth_header(seeded[BUYER])).json()
    assert paid["status"] == "paid"


@pytest.mark.parametrize("end_hold", ["expire", "cancel"])
def test_simulated_payment_cannot_revive_an_ended_hold(client, seeded, simulated, db_session, end_hold):
    token = seeded[BUYER]
    headers = auth_header(token)
    checkout = _buy(client, token)
    order_id = checkout["order"]["id"]
    if end_hold == "expire":
        _expire(db_session)
    else:
        response = client.patch(f"/api/orders/{order_id}/status", json={"status": "cancelled"}, headers=headers)
        assert response.status_code == 200

    response = client.post("/api/payments/simulate", json={"orderId": order_id}, headers=headers)
    assert response.status_code == 409
    order = _order(client, token, order_id)
    assert (order["status"], order["payment"], order["razorpayId"], order["needsRefund"]) == (
        "cancelled", "failed", None, False,
    )
    assert client.get("/api/listings/1041", headers=headers).json()["status"] == "live"


def test_simulate_only_for_your_own_order(client, seeded, simulated):
    order_id = _buy(client, seeded[BUYER])["order"]["id"]
    res = client.post("/api/payments/simulate", json={"orderId": order_id}, headers=auth_header(seeded[OTHER_BUYER]))
    assert res.status_code == 404


def test_simulate_route_does_not_exist_when_razorpay_keys_are_set(client, seeded, razorpay_mode):
    order_id = _buy(client, seeded[BUYER])["order"]["id"]
    res = client.post("/api/payments/simulate", json={"orderId": order_id}, headers=auth_header(seeded[BUYER]))
    assert res.status_code == 404
    assert _order(client, seeded[BUYER], order_id)["status"] == "placed"


# ------------------------------------------------------------------ Razorpay verify

def test_razorpay_checkout_details(client, seeded, razorpay_mode):
    checkout = _buy(client, seeded[BUYER])
    assert (checkout["mode"], checkout["keyId"]) == ("razorpay", "rzp_test_PUBLICKEY")
    assert checkout["gatewayOrderId"].startswith("order_TEST")
    assert KEY_SECRET not in json.dumps(checkout)                        # the secret never leaves the server


def _verify(client, token, gateway_order_id, payment_id, signature):
    return client.post("/api/payments/verify", headers=auth_header(token), json={
        "razorpay_order_id": gateway_order_id,   # snake_case, exactly as Checkout.js returns it
        "razorpay_payment_id": payment_id,
        "razorpay_signature": signature,
    })


def _gateway_payment(checkout, payment_id, **overrides):
    return {"id": payment_id, "order_id": checkout["gatewayOrderId"], "amount": checkout["amountPaise"],
            "currency": "INR", "status": "captured", **overrides}


def test_valid_signature_marks_paid(client, seeded, razorpay_mode):
    checkout = _buy(client, seeded[BUYER])
    oid = checkout["gatewayOrderId"]
    sig = _sign(KEY_SECRET, f"{oid}|pay_OK1".encode())
    for payment_id in ("pay_OK1", "pay_OTHER"):
        razorpay_mode[payment_id] = _gateway_payment(checkout, payment_id)

    res = _verify(client, seeded[BUYER], oid, "pay_OK1", sig)
    assert res.status_code == 200, res.text
    assert (res.json()["status"], res.json()["razorpayId"]) == ("paid", "pay_OK1")

    replay = _verify(client, seeded[BUYER], oid, "pay_OK1", sig)          # same callback twice
    assert replay.status_code == 200 and replay.json()["status"] == "paid"
    other = _verify(client, seeded[BUYER], oid, "pay_OTHER", _sign(KEY_SECRET, f"{oid}|pay_OTHER".encode()))
    assert other.status_code == 409                                       # can't pay a paid order again


def test_authorization_waits_for_capture_and_order_detail_can_reconcile(client, seeded, razorpay_mode):
    token = seeded[BUYER]
    checkout = _buy(client, token)
    oid = checkout["gatewayOrderId"]
    pid = "pay_PENDING"
    razorpay_mode[pid] = _gateway_payment(checkout, pid, status="authorized")
    response = _verify(client, token, oid, pid, _sign(KEY_SECRET, f"{oid}|{pid}".encode()))
    assert response.status_code == 200
    waiting = response.json()
    assert (waiting["status"], waiting["payment"], waiting["allowedActions"]) == ("placed", "pending", [])
    resumed = _buy(client, token)
    assert resumed["resumed"] and resumed["gatewayOrderId"] == oid
    assert resumed["order"]["allowedActions"] == []
    cancel = client.patch(f"/api/orders/{waiting['id']}/status",
                          headers=auth_header(token), json={"status": "cancelled"})
    assert cancel.status_code == 409

    razorpay_mode[pid]["status"] = "captured"
    assert _order(client, token, waiting["id"])["status"] == "paid"


@pytest.mark.parametrize("changed", [
    {"amount": 1}, {"currency": "USD"}, {"order_id": "order_OTHER"}, {"id": "pay_OTHER"},
])
def test_verified_callback_rejects_inconsistent_gateway_payment(client, seeded, razorpay_mode, changed):
    token = seeded[BUYER]
    checkout = _buy(client, token)
    oid = checkout["gatewayOrderId"]
    pid = "pay_CHECKED"
    razorpay_mode[pid] = {**_gateway_payment(checkout, pid), **changed}
    res = _verify(client, token, oid, pid, _sign(KEY_SECRET, f"{oid}|{pid}".encode()))
    assert res.status_code == 400
    assert _order(client, token, checkout["order"]["id"])["status"] == "placed"


def test_simulated_hold_does_not_resume_through_razorpay(client, seeded, razorpay_mode):
    # Start with a simulated hold, then switch the server to its test account.
    token = seeded[BUYER]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(settings, "razorpay_key_id", None)
        patch.setattr(payments, "create_gateway_order", lambda *args, **kwargs: "sim_order_existing")
        checkout = _buy(client, token)
    result = client.post("/api/orders", headers=auth_header(token), json={"listingId": checkout["order"]["listingId"]})
    assert (result.status_code, checkout["mode"]) == (409, "simulated")
    fake = client.post("/api/payments/simulate", headers=auth_header(token), json={"orderId": checkout["order"]["id"]})
    assert fake.status_code == 404


@pytest.mark.parametrize("tamper", ["signature", "payment_id", "wrong_secret"])
def test_tampered_callback_is_rejected_and_nothing_changes(client, seeded, razorpay_mode, tamper):
    """PPT slide 15: '0 false PAID, including a tampered callback'."""
    checkout = _buy(client, seeded[BUYER])
    oid = checkout["gatewayOrderId"]
    good = _sign(KEY_SECRET, f"{oid}|pay_REAL".encode())
    attempt = {
        "signature": ("pay_REAL", good[:-1] + ("0" if good[-1] != "0" else "1")),
        "payment_id": ("pay_FAKE", good),                                  # signature for a different payment
        "wrong_secret": ("pay_REAL", _sign("guessed_secret", f"{oid}|pay_REAL".encode())),
    }[tamper]

    res = _verify(client, seeded[BUYER], oid, *attempt)
    assert res.status_code == 400
    order = _order(client, seeded[BUYER], checkout["order"]["id"])
    assert (order["status"], order["payment"], order["razorpayId"]) == ("placed", "pending", None)
    lot = client.get("/api/listings/1041", headers=auth_header(seeded[BUYER])).json()
    assert lot["status"] == "reserved"


def test_verify_is_only_for_the_orders_buyer(client, seeded, razorpay_mode):
    oid = _buy(client, seeded[BUYER])["gatewayOrderId"]
    res = _verify(client, seeded[OTHER_BUYER], oid, "pay_X", _sign(KEY_SECRET, f"{oid}|pay_X".encode()))
    assert res.status_code == 404


def test_verify_in_simulated_mode_is_refused(client, seeded, simulated):
    checkout = _buy(client, seeded[BUYER])
    assert _verify(client, seeded[BUYER], checkout["gatewayOrderId"], "pay_X", "sig").status_code == 400


# ------------------------------------------------------------------ webhook

def _webhook(client, event: dict, secret=WEBHOOK_SECRET):
    raw = json.dumps(event).encode()
    return client.post("/api/payments/webhook", content=raw,
                       headers={"Content-Type": "application/json", "X-Razorpay-Signature": _sign(secret, raw)})


def _event(kind, gateway_order_id, amount, payment_id="pay_WH1", method="upi"):
    state = {"payment.failed": "failed", "payment.authorized": "authorized"}.get(kind, "captured")
    return {"event": kind, "payload": {"payment": {"entity": {
        "id": payment_id, "order_id": gateway_order_id, "amount": amount, "currency": "INR",
        "method": method, "status": state}}}}


def test_webhook_marks_paid_once(client, seeded, razorpay_mode):
    checkout = _buy(client, seeded[BUYER])
    event = _event("payment.captured", checkout["gatewayOrderId"], checkout["amountPaise"])

    assert _webhook(client, event).json() == {"status": "paid"}
    order = _order(client, seeded[BUYER], checkout["order"]["id"])
    assert (order["status"], order["method"]) == ("paid", "UPI")
    events_before = len(order["events"])

    assert _webhook(client, event).json() == {"status": "paid"}              # Razorpay retries
    _webhook(client, _event("payment.failed", checkout["gatewayOrderId"], checkout["amountPaise"]))
    _webhook(client, _event("payment.authorized", checkout["gatewayOrderId"], checkout["amountPaise"]))
    assert _order(client, seeded[BUYER], checkout["order"]["id"])["payment"] == "paid"
    assert len(_order(client, seeded[BUYER], checkout["order"]["id"])["events"]) == events_before


def test_webhook_after_verify_fills_in_the_method(client, seeded, razorpay_mode):
    checkout = _buy(client, seeded[BUYER])
    oid = checkout["gatewayOrderId"]
    razorpay_mode["pay_WH1"] = _gateway_payment(checkout, "pay_WH1")
    _verify(client, seeded[BUYER], oid, "pay_WH1", _sign(KEY_SECRET, f"{oid}|pay_WH1".encode()))
    _webhook(client, _event("payment.captured", oid, checkout["amountPaise"], method="card"))
    assert _order(client, seeded[BUYER], checkout["order"]["id"])["method"] == "Card"


def test_webhook_rejects_bad_signature_and_wrong_amount(client, seeded, razorpay_mode):
    checkout = _buy(client, seeded[BUYER])
    oid = checkout["gatewayOrderId"]

    assert _webhook(client, _event("payment.captured", oid, checkout["amountPaise"]), secret="nope").status_code == 400
    assert _webhook(client, _event("payment.captured", oid, 100)).json() == {"status": "mismatch"}
    wrong_currency = _event("payment.captured", oid, checkout["amountPaise"])
    wrong_currency["payload"]["payment"]["entity"]["currency"] = "USD"
    assert _webhook(client, wrong_currency).json() == {"status": "mismatch"}
    assert _order(client, seeded[BUYER], checkout["order"]["id"])["status"] == "placed"


def test_webhook_failure_and_unknown_orders(client, seeded, razorpay_mode):
    checkout = _buy(client, seeded[BUYER])
    assert _webhook(client, _event("payment.failed", checkout["gatewayOrderId"], checkout["amountPaise"])).json() == {"status": "failed"}
    assert _order(client, seeded[BUYER], checkout["order"]["id"])["status"] == "placed"
    assert _webhook(client, _event("payment.captured", "order_UNKNOWN", 1)).json() == {"status": "ignored"}


def test_webhook_is_off_without_a_secret(client, seeded, razorpay_mode, monkeypatch):
    monkeypatch.setattr(settings, "razorpay_webhook_secret", None)
    assert _webhook(client, _event("payment.captured", "order_X", 1)).status_code == 404


# ------------------------------------------------------------------ late payments

def _expire(db_session, listing_id=1041):
    db_session.get(Listing, listing_id).reserved_until = utcnow() - timedelta(minutes=1)
    db_session.commit()


def test_late_payment_still_wins_if_the_lot_is_free(client, seeded, razorpay_mode, db_session):
    checkout = _buy(client, seeded[BUYER])
    _expire(db_session)
    client.get("/api/listings", headers=auth_header(seeded[BUYER]))       # triggers the release
    oid = checkout["gatewayOrderId"]
    razorpay_mode["pay_LATE"] = _gateway_payment(checkout, "pay_LATE")

    res = _verify(client, seeded[BUYER], oid, "pay_LATE", _sign(KEY_SECRET, f"{oid}|pay_LATE".encode()))
    assert res.status_code == 200 and res.json()["status"] == "paid"
    assert client.get("/api/listings/1041", headers=auth_header(seeded[BUYER])).json()["status"] == "sold"


def test_late_payment_after_someone_else_bought_it_needs_a_refund(client, seeded, razorpay_mode, db_session):
    first = _buy(client, seeded[BUYER])
    _expire(db_session)
    second = _buy(client, seeded[OTHER_BUYER])                            # lot was free again, they took it
    oid2 = second["gatewayOrderId"]
    razorpay_mode["pay_2"] = _gateway_payment(second, "pay_2")
    _verify(client, seeded[OTHER_BUYER], oid2, "pay_2", _sign(KEY_SECRET, f"{oid2}|pay_2".encode()))

    oid1 = first["gatewayOrderId"]
    razorpay_mode["pay_1"] = _gateway_payment(first, "pay_1")
    res = _verify(client, seeded[BUYER], oid1, "pay_1", _sign(KEY_SECRET, f"{oid1}|pay_1".encode()))
    assert res.status_code == 409 and "refunded" in res.json()["detail"]
    order = _order(client, seeded[BUYER], first["order"]["id"])
    assert (order["status"], order["payment"]) == ("cancelled", "paid")
    assert "refund needed" in order["events"][-1]["note"]
    assert db_session.query(Order).filter(Order.listing_id == 1041, Order.status == OrderStatus.paid).count() == 1


# ------------------------------------------------------------------ the real SDK call

def test_razorpay_order_create_payload(monkeypatch):
    """Calls the real create_gateway_order with the SDK's Client replaced, to pin the payload."""
    import razorpay

    seen = {}

    class FakeOrders:
        def create(self, data, timeout):
            seen["data"] = data
            seen["timeout"] = timeout
            return {"id": "order_FROMSDK", "amount": data["amount"]}

    class FakeClient:
        def __init__(self, auth):
            seen["auth"] = auth
            self.order = FakeOrders()

    monkeypatch.setattr(settings, "razorpay_key_id", "rzp_test_K")
    monkeypatch.setattr(settings, "razorpay_key_secret", "S")
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "W")
    monkeypatch.setattr(razorpay, "Client", FakeClient)

    assert payments.create_gateway_order(243750, receipt="ORD-1", notes={"order": "ORD-1"}) == "order_FROMSDK"
    assert seen["auth"] == ("rzp_test_K", "S")
    assert seen["timeout"] == payments.GATEWAY_TIMEOUT
    assert seen["data"] == {"amount": 243750, "currency": "INR", "receipt": "ORD-1", "notes": {"order": "ORD-1"}}


@pytest.mark.parametrize("key_id, secret, webhook, expected", [
    ("", "", "", False), ("rzp_test_K", "server-secret", "webhook-secret", True),
    ("rzp_test_K", "server-secret", "", None), ("rzp_live_K", "server-secret", "webhook-secret", None),
])
def test_razorpay_settings_are_all_or_none_and_test_mode_only(key_id, secret, webhook, expected):
    configuration = dict(razorpay_key_id=key_id, razorpay_key_secret=secret, razorpay_webhook_secret=webhook)
    if expected is None:
        with pytest.raises(ValidationError) as exc:
            Settings(_env_file=None, **configuration)
        assert "server-secret" not in str(exc.value)
    else:
        assert Settings(_env_file=None, **configuration).razorpay_enabled is expected
