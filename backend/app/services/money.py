"""Money helpers. Everything is stored as integer paise (₹1 = 100 paise),
which is also what Razorpay expects, so there are no float rounding surprises."""

from decimal import ROUND_HALF_UP, Decimal


def rupees_to_paise(rupees: float | int | Decimal) -> int:
    return int((Decimal(str(rupees)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def paise_to_rupees(paise: int) -> float:
    """For API responses: the frontend shows ₹ values (e.g. pricePerKg: 195)."""
    return paise / 100


def order_amounts(
    weight_kg: Decimal, price_per_kg_paise: int, fee_percent: int
) -> tuple[int, int, int]:
    """(amount, platform_fee, payout) in paise for buying a whole lot.

    Always compute this on the server. Never accept an amount from the client.
    """
    amount = (Decimal(weight_kg) * price_per_kg_paise).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    fee = (amount * fee_percent / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(amount), int(fee), int(amount - fee)
