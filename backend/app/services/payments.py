"""The payment gateway: Razorpay (test mode) when keys are set, simulated otherwise.

Only this file talks to Razorpay. The rest of the app asks for:
    create_gateway_order(amount_paise, receipt)   -> gateway order id
    payment_signature_ok(order_id, payment_id, signature)
    webhook_signature_ok(raw_body, signature)

Signatures follow Razorpay's rules (same maths as razorpay.Utility.verify_signature):
    payment: hex HMAC-SHA256 of "<order_id>|<payment_id>" keyed with the KEY SECRET
    webhook: hex HMAC-SHA256 of the raw request body keyed with the WEBHOOK SECRET
They are recomputed here with hmac.compare_digest so the check works on raw
bytes and never depends on network access.
"""

import hashlib
import hmac
import uuid

from app.core.config import settings


class GatewayError(Exception):
    """Razorpay was unreachable or refused the order. The caller rolls back the reservation."""


def mode() -> str:
    return "razorpay" if settings.razorpay_enabled else "simulated"


def create_gateway_order(amount_paise: int, receipt: str, notes: dict[str, str]) -> str:
    if not settings.razorpay_enabled:
        return f"sim_order_{uuid.uuid4().hex[:14]}"

    import razorpay  # imported lazily so the simulated mode never needs the SDK

    client = razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))
    try:
        order = client.order.create(
            data={
                "amount": amount_paise,       # server-computed; the browser never sends an amount
                "currency": "INR",
                "receipt": receipt,           # our order code, e.g. ORD-2301
                "payment_capture": True,      # capture automatically, no manual step
                "notes": notes,
            }
        )
    except Exception as exc:  # network, bad keys, Razorpay outage
        raise GatewayError(str(exc) or type(exc).__name__) from exc
    return order["id"]


def _hmac_hex(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def payment_signature_ok(gateway_order_id: str, payment_id: str, signature: str) -> bool:
    if not settings.razorpay_enabled:
        return False  # in simulated mode nothing can be "verified"; use the simulate endpoint
    expected = _hmac_hex(settings.razorpay_key_secret, f"{gateway_order_id}|{payment_id}".encode())
    return hmac.compare_digest(expected, signature or "")


def webhook_signature_ok(raw_body: bytes, signature: str | None) -> bool:
    if not settings.razorpay_webhook_secret or not signature:
        return False
    return hmac.compare_digest(_hmac_hex(settings.razorpay_webhook_secret, raw_body), signature)


def simulated_payment_id() -> str:
    return f"sim_pay_{uuid.uuid4().hex[:14]}"


def refund_payment(payment_id: str, amount_paise: int, receipt: str) -> str:
    """Full refund. Returns the refund id. Simulated payments (and simulated mode) get a
    sim_rfnd_ id; real ones call Razorpay's refund API in test mode."""
    if not settings.razorpay_enabled or payment_id.startswith("sim_pay_"):
        return f"sim_rfnd_{uuid.uuid4().hex[:14]}"

    import razorpay

    client = razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))
    try:
        refund = client.payment.refund(payment_id, {"amount": amount_paise, "speed": "normal", "receipt": receipt})
    except Exception as exc:
        raise GatewayError(str(exc) or type(exc).__name__) from exc
    return refund["id"]
