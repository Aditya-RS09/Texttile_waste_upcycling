"""Dashboard shapes. Field names follow flow/src/data/dashboard.js (SELLER_SUMMARY,
BUYER_SUMMARY, *_CHART, *_ACTIVITY) so the React dashboards swap the import
for an API call. The deltas that were hard-coded in the JSX ("+22% this month",
"+₹18,400", "2 added this week"...) are real fields here.

`None` means "not available yet" (e.g. CO2 while the reference factors are
placeholders, or AI-kept % before any AI drafts); the UI shows "—", never a fake number.
"""

from datetime import datetime

from app.schemas.base import CamelModel


class SellerSummary(CamelModel):
    waste_saved_kg: float              # delivered kg, all time
    waste_saved_this_month_kg: float
    waste_saved_change_percent: int | None   # this month vs last month
    earned_rupees: float               # payouts of delivered orders
    earned_this_month_rupees: float
    live_listings: int
    listings_added_this_week: int
    ai_kept_percent: int | None        # of AI drafts published unedited (PPT target 85%)
    ai_drafts: int                     # how many AI drafts that % is based on
    pending_payout: float              # withdrawable + upcoming
    withdrawable_payout: float         # delivered, not yet withdrawn
    upcoming_payout: float             # paid, not delivered yet
    orders_to_pack: int                # paid, waiting for pickup
    avg_price_per_kg: float | None     # weighted by kg over sold orders
    posted_this_month_kg: float
    posted_change_percent: int | None  # kg listed this month vs last month
    co2_saved_kg: float | None
    profile_score: int


class BuyerSummary(CamelModel):
    fabric_bought_kg: float            # delivered kg, all time
    bought_this_month_kg: float        # paid this month
    spent_rupees: float                # all paid orders (not refunded)
    active_orders: int                 # awaiting payment, paid, picked up, in transit
    delivered_this_month: int
    saved_lots: int
    saved_lots_available: int          # saved lots still live
    avg_saving_percent: int | None     # vs buying new fabric
    co2_saved_kg: float | None
    match_accuracy: int | None         # % of rated matches marked useful
    match_ratings: int


class ChartPoint(CamelModel):
    label: str   # "Aug"
    value: float  # kg


class ActivityItem(CamelModel):
    icon: str
    text: str
    meta: str | None
    tone: str
    time: datetime  # UTC; the UI shows "2h ago"


class FibreImpact(CamelModel):
    fibre: str
    kg: float
    orders: int


class ImpactRecordOut(CamelModel):
    order_id: int
    order_code: str
    listing_title: str
    fibre: str
    kg: float
    co2_kg: float | None          # None while the fibre's CO2 factor is a placeholder
    earned_rupees: float          # the seller's payout for this order
    buyer_saved_rupees: float | None  # vs new fabric; None while the new-fabric price is a placeholder
    delivered_on: str


class ImpactReport(CamelModel):
    """GET /api/impact: the Impact pages. Built only from impact_records
    (one per delivered order), scoped to the caller: a seller's sales, a
    buyer's purchases, or everything for an admin."""
    delivered_orders: int
    kg_diverted: float
    co2_avoided_kg: float | None
    earned_rupees: float              # payouts to garment units for these orders
    buyer_saved_rupees: float | None  # vs buying the same kg new
    by_fibre: list[FibreImpact]       # biggest first
    by_month: list[ChartPoint]        # kg diverted per month, last 6
    records: list[ImpactRecordOut]    # newest 20


class PublicStats(CamelModel):
    """The three numbers on the login page."""
    waste_saved_kg: float
    earned_by_factories_rupees: float
    live_listings: int
    units: int
    delivered_orders: int


class WithdrawOut(CamelModel):
    settled_rupees: float
    orders: list[str]   # ORD-codes that were settled
    settled_at: datetime
