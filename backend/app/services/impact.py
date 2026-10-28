"""Impact: exactly one record per delivered order (PPT slide 15: "1 impact record per order").

    kg diverted     = the order's weight
    CO2 avoided     = kg x the fibre's co2_factor_kg_per_kg            (reference_prices)
    buyer saved     = kg x new-fabric price per kg - what they paid   (never below 0)
    seller earned   = the order's payout

While a fibre's CO2 factor or new-fabric price is still the 0 placeholder, those
two values are stored as 0 and the dashboards report them as "not available"
instead of inventing a number (docs/decisions.md).

Written inside services/fulfilment.move(... delivered), in the same commit;
the UNIQUE(order_id) constraint backs up the "exactly once" rule.
"""

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ImpactRecord, Order
from app.services.pricing import reference_row


def record_impact(db: Session, order: Order) -> ImpactRecord:
    existing = db.scalar(select(ImpactRecord).where(ImpactRecord.order_id == order.id))
    if existing is not None:
        return existing

    ref = reference_row(db, order.listing.fibre)
    kg = Decimal(order.weight_kg)
    co2_factor = Decimal(ref.co2_factor_kg_per_kg) if ref else Decimal("0")
    new_price = ref.new_fabric_price_per_kg_paise if ref else 0

    new_fabric_cost = (kg * new_price).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    record = ImpactRecord(
        order_id=order.id,
        seller_id=order.seller_id,
        buyer_id=order.buyer_id,
        kg_diverted=kg,
        co2_avoided_kg=(kg * co2_factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        seller_earned_paise=order.payout_paise,
        buyer_saved_paise=max(0, int(new_fabric_cost) - order.amount_paise) if new_price > 0 else 0,
    )
    if order.delivered_at:
        record.created_at = order.delivered_at
    db.add(record)
    return record
