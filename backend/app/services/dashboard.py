"""Every number on the seller and buyer dashboards, computed from real rows.

Aggregation is done in Python over the user's own orders/listings. At this
project's scale (tens of users, hundreds of lots) that's fast, and it stays
identical on SQLite (tests) and MySQL (no dialect-specific date functions).
Month buckets are UTC calendar months; charts show the last 6 including this one.
"""

import calendar
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    ImpactRecord,
    Listing,
    ListingStatus,
    Notification,
    Order,
    OrderStatus,
    PayoutStatus,
    SavedListing,
    User,
    UserRole,
)
from app.schemas.dashboard import (
    ActivityItem,
    BuyerSummary,
    ChartPoint,
    FibreImpact,
    ImpactRecordOut,
    ImpactReport,
    PublicStats,
    SellerSummary,
)
from app.services.matching import match_accuracy
from app.services.money import paise_to_rupees
from app.services.orders import utcnow
from app.services.profile import profile_status

SOLD = (OrderStatus.paid, OrderStatus.picked_up, OrderStatus.in_transit, OrderStatus.delivered)
ACTIVE = (OrderStatus.placed, OrderStatus.paid, OrderStatus.picked_up, OrderStatus.in_transit)


# ---------------------------------------------------------------- helpers

def _month(dt: datetime | None) -> tuple[int, int] | None:
    return (dt.year, dt.month) if dt else None


def last_months(now: datetime, n: int = 6) -> list[tuple[int, int]]:
    y, m = now.year, now.month
    out = []
    for _ in range(n):
        out.append((y, m))
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return out[::-1]  # oldest first, like the chart reads


def _change_percent(this: float, last: float) -> int | None:
    return round(100 * (this - last) / last) if last else None


def _kg(value) -> float:
    return round(float(value or 0), 2)


def _monthly_series(rows: list[tuple[datetime | None, Decimal]], now: datetime) -> list[ChartPoint]:
    months = last_months(now)
    totals = {ym: Decimal(0) for ym in months}
    for when, kg in rows:
        ym = _month(when)
        if ym in totals:
            totals[ym] += Decimal(kg)
    return [ChartPoint(label=calendar.month_abbr[m], value=_kg(totals[(y, m)])) for y, m in months]


def _previous(ym: tuple[int, int]) -> tuple[int, int]:
    y, m = ym
    return (y - 1, 12) if m == 1 else (y, m - 1)


# ---------------------------------------------------------------- seller

def seller_summary(db: Session, seller: User) -> SellerSummary:
    now = utcnow()
    this_month, last_month = _month(now), _previous(_month(now))

    orders = db.scalars(select(Order).where(Order.seller_id == seller.id)).all()
    listings = db.scalars(select(Listing).where(Listing.seller_id == seller.id)).all()
    impact = db.scalars(select(ImpactRecord).where(ImpactRecord.seller_id == seller.id)).all()

    delivered = [o for o in orders if o.status is OrderStatus.delivered]
    delivered_kg = lambda ym: sum((o.weight_kg for o in delivered if _month(o.delivered_at) == ym), Decimal(0))
    sold = [o for o in orders if o.status in SOLD]
    sold_kg = sum((o.weight_kg for o in sold), Decimal(0))

    # AI-kept %: only lots published from a real AI draft (the rule-based fallback isn't "AI")
    ai_lots = [l for l in listings if l.ai_kept is not None and (l.ai_raw or {}).get("source") == "ai"]
    posted = [l for l in listings if l.status is not ListingStatus.draft]
    posted_kg = lambda ym: sum((l.weight_kg for l in posted if _month(l.created_at) == ym), Decimal(0))

    withdrawable = sum(o.payout_paise for o in delivered if o.payout_status is PayoutStatus.pending)
    upcoming = sum(o.payout_paise for o in orders if o.status in (OrderStatus.paid, OrderStatus.picked_up,
                                                                  OrderStatus.in_transit))
    co2 = sum((r.co2_avoided_kg for r in impact), Decimal(0))

    return SellerSummary(
        waste_saved_kg=_kg(sum((o.weight_kg for o in delivered), Decimal(0))),
        waste_saved_this_month_kg=_kg(delivered_kg(this_month)),
        waste_saved_change_percent=_change_percent(float(delivered_kg(this_month)), float(delivered_kg(last_month))),
        earned_rupees=paise_to_rupees(sum(o.payout_paise for o in delivered)),
        earned_this_month_rupees=paise_to_rupees(sum(o.payout_paise for o in delivered
                                                     if _month(o.delivered_at) == this_month)),
        live_listings=sum(1 for l in listings if l.status is ListingStatus.live),
        listings_added_this_week=sum(1 for l in posted if l.created_at >= now - timedelta(days=7)),
        ai_kept_percent=round(100 * sum(1 for l in ai_lots if l.ai_kept) / len(ai_lots)) if ai_lots else None,
        ai_drafts=len(ai_lots),
        pending_payout=paise_to_rupees(withdrawable + upcoming),
        withdrawable_payout=paise_to_rupees(withdrawable),
        upcoming_payout=paise_to_rupees(upcoming),
        orders_to_pack=sum(1 for o in orders if o.status is OrderStatus.paid),
        avg_price_per_kg=round(paise_to_rupees(sum(o.amount_paise for o in sold)) / float(sold_kg), 2) if sold_kg else None,
        posted_this_month_kg=_kg(posted_kg(this_month)),
        posted_change_percent=_change_percent(float(posted_kg(this_month)), float(posted_kg(last_month))),
        co2_saved_kg=_kg(co2) if co2 > 0 else None,
        profile_score=profile_status(seller)[0],
    )


def seller_chart(db: Session, seller: User) -> list[ChartPoint]:
    """Kilograms listed each month (drafts excluded)."""
    rows = db.execute(select(Listing.created_at, Listing.weight_kg).where(
        Listing.seller_id == seller.id, Listing.status != ListingStatus.draft)).all()
    return _monthly_series(rows, utcnow())


# ---------------------------------------------------------------- buyer

def buyer_summary(db: Session, buyer: User) -> BuyerSummary:
    now = utcnow()
    this_month = _month(now)
    orders = db.scalars(select(Order).where(Order.buyer_id == buyer.id)).all()
    impact = db.scalars(select(ImpactRecord).where(ImpactRecord.buyer_id == buyer.id)).all()
    saved = db.scalars(select(Listing).join(SavedListing, SavedListing.listing_id == Listing.id)
                       .where(SavedListing.user_id == buyer.id)).all()

    paid = [o for o in orders if o.status in SOLD]
    delivered = [o for o in orders if o.status is OrderStatus.delivered]

    # % saved vs new fabric: only deliveries whose fibre has a real new-fabric price (saved > 0)
    priced = [r for r in impact if r.buyer_saved_paise > 0]
    paid_for_priced = {r.order_id for r in priced}
    spent_on_priced = sum(o.amount_paise for o in orders if o.id in paid_for_priced)
    saved_paise = sum(r.buyer_saved_paise for r in priced)
    co2 = sum((r.co2_avoided_kg for r in impact), Decimal(0))
    accuracy, ratings = match_accuracy(db, buyer)

    return BuyerSummary(
        fabric_bought_kg=_kg(sum((o.weight_kg for o in delivered), Decimal(0))),
        bought_this_month_kg=_kg(sum((o.weight_kg for o in paid if _month(o.paid_at) == this_month), Decimal(0))),
        spent_rupees=paise_to_rupees(sum(o.amount_paise for o in paid)),
        active_orders=sum(1 for o in orders if o.status in ACTIVE),
        delivered_this_month=sum(1 for o in delivered if _month(o.delivered_at) == this_month),
        saved_lots=len(saved),
        saved_lots_available=sum(1 for l in saved if l.status is ListingStatus.live),
        avg_saving_percent=round(100 * saved_paise / (saved_paise + spent_on_priced)) if priced else None,
        co2_saved_kg=_kg(co2) if co2 > 0 else None,
        match_accuracy=accuracy,
        match_ratings=ratings,
    )


def buyer_chart(db: Session, buyer: User) -> list[ChartPoint]:
    """Kilograms bought (paid) each month."""
    rows = db.execute(select(Order.paid_at, Order.weight_kg).where(
        Order.buyer_id == buyer.id, Order.status.in_(SOLD))).all()
    return _monthly_series(rows, utcnow())


# ---------------------------------------------------------------- shared

def activity(db: Session, user: User, limit: int = 6) -> list[ActivityItem]:
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id)
                      .order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit))
    return [ActivityItem(icon=n.icon, text=n.text, meta=n.meta, tone=n.tone,
                         time=n.created_at.replace(tzinfo=timezone.utc)) for n in rows]


def impact_report(db: Session, user: User, recent: int = 20) -> ImpactReport:
    """The Impact pages: only impact_records (one per delivered order), never estimates.
    CO2 and buyer savings stay None while their reference factors are the 0 placeholders."""
    stmt = select(ImpactRecord).options(selectinload(ImpactRecord.order).selectinload(Order.listing))
    if user.role is UserRole.seller:
        stmt = stmt.where(ImpactRecord.seller_id == user.id)
    elif user.role is UserRole.buyer:
        stmt = stmt.where(ImpactRecord.buyer_id == user.id)
    records = db.scalars(stmt.order_by(ImpactRecord.created_at.desc(), ImpactRecord.id.desc())).all()

    co2 = sum((r.co2_avoided_kg for r in records), Decimal(0))
    saved = sum(r.buyer_saved_paise for r in records)
    fibres: dict[str, list] = {}
    for r in records:
        bucket = fibres.setdefault(r.order.listing.fibre, [Decimal(0), 0])
        bucket[0] += r.kg_diverted
        bucket[1] += 1

    return ImpactReport(
        delivered_orders=len(records),
        kg_diverted=_kg(sum((r.kg_diverted for r in records), Decimal(0))),
        co2_avoided_kg=_kg(co2) if co2 > 0 else None,
        earned_rupees=paise_to_rupees(sum(r.seller_earned_paise for r in records)),
        buyer_saved_rupees=paise_to_rupees(saved) if saved > 0 else None,
        by_fibre=[FibreImpact(fibre=f, kg=_kg(kg), orders=n)
                  for f, (kg, n) in sorted(fibres.items(), key=lambda item: item[1][0], reverse=True)],
        by_month=_monthly_series([(r.created_at, r.kg_diverted) for r in records], utcnow()),
        records=[
            ImpactRecordOut(
                order_id=r.order_id, order_code=r.order.code, listing_title=r.order.listing.title,
                fibre=r.order.listing.fibre, kg=_kg(r.kg_diverted),
                co2_kg=_kg(r.co2_avoided_kg) if r.co2_avoided_kg > 0 else None,
                earned_rupees=paise_to_rupees(r.seller_earned_paise),
                buyer_saved_rupees=paise_to_rupees(r.buyer_saved_paise) if r.buyer_saved_paise > 0 else None,
                delivered_on=r.created_at.date().isoformat(),
            )
            for r in records[:recent]
        ],
    )


def public_stats(db: Session) -> PublicStats:
    kg, earned, count = db.execute(select(
        func.coalesce(func.sum(ImpactRecord.kg_diverted), 0),
        func.coalesce(func.sum(ImpactRecord.seller_earned_paise), 0),
        func.count(ImpactRecord.id),
    )).one()
    return PublicStats(
        waste_saved_kg=_kg(kg),
        earned_by_factories_rupees=paise_to_rupees(int(earned)),
        live_listings=db.scalar(select(func.count()).select_from(Listing).where(Listing.status == ListingStatus.live)),
        units=db.scalar(select(func.count()).select_from(User).where(User.role == UserRole.seller)),
        delivered_orders=count,
    )


def seller_orders_for_report(db: Session, seller: User) -> list[Order]:
    return db.scalars(
        select(Order).options(selectinload(Order.listing), selectinload(Order.buyer))
        .where(Order.seller_id == seller.id).order_by(Order.placed_at.desc(), Order.id.desc())
    ).all()
