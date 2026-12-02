"""Dashboards, money and the public numbers.

    GET  /api/seller/summary | chart | activity      seller dashboard (dashboard.js shapes)
    POST /api/seller/withdraw                        simulated settlement of delivered payouts
    GET  /api/seller/report.csv                      "Download report" (opens in Excel)
    GET  /api/buyer/summary | chart | activity       buyer dashboard
    GET  /api/impact                                 Impact pages: your impact records (admin: all)
    GET  /api/public/stats                           login page numbers (no login needed)
"""

import csv
import io
from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.session import get_db
from app.models import ImpactRecord, Order, OrderStatus, PayoutStatus, User, UserRole
from app.schemas.dashboard import (
    ActivityItem,
    BuyerSummary,
    ChartPoint,
    ImpactReport,
    PublicStats,
    SellerSummary,
    WithdrawOut,
)
from app.services import dashboard
from app.services.money import paise_to_rupees
from app.services.notifications import notify, rupees
from app.services.orders import release_expired_reservations, utcnow

router = APIRouter(tags=["dashboards"])
seller_only = require_role(UserRole.seller)
buyer_only = require_role(UserRole.buyer)


# ---------------------------------------------------------------- seller

@router.get("/seller/summary", response_model=SellerSummary)
def seller_summary(seller: User = Depends(seller_only), db: Session = Depends(get_db)) -> SellerSummary:
    release_expired_reservations(db)
    return dashboard.seller_summary(db, seller)


@router.get("/seller/chart", response_model=list[ChartPoint])
def seller_chart(seller: User = Depends(seller_only), db: Session = Depends(get_db)) -> list[ChartPoint]:
    return dashboard.seller_chart(db, seller)


@router.get("/seller/activity", response_model=list[ActivityItem])
def seller_activity(seller: User = Depends(seller_only), db: Session = Depends(get_db)) -> list[ActivityItem]:
    return dashboard.activity(db, seller)


@router.post("/seller/withdraw", response_model=WithdrawOut)
def withdraw(seller: User = Depends(seller_only), db: Session = Depends(get_db)) -> WithdrawOut:
    """Simulated settlement (docs/decisions.md): real payouts need RazorpayX + KYC.
    Only delivered orders are withdrawable; each is settled once."""
    due = db.scalars(select(Order).where(
        Order.seller_id == seller.id, Order.status == OrderStatus.delivered,
        Order.payout_status == PayoutStatus.pending)).all()
    if not due:
        raise HTTPException(status.HTTP_409_CONFLICT, "Nothing to withdraw yet. Payouts unlock when an order is delivered.")
    now = utcnow()
    total = 0
    for order in due:
        order.payout_status = PayoutStatus.settled
        order.payout_settled_at = now
        total += order.payout_paise
    notify(db, seller.id, "payout", "🏦", f"{rupees(total)} sent to your bank account",
           f"{len(due)} order{'s' if len(due) != 1 else ''} settled (simulated payout)", "ok")
    db.commit()
    return WithdrawOut(settled_rupees=paise_to_rupees(total), orders=[o.code for o in due],
                       settled_at=now.replace(tzinfo=timezone.utc))


REPORT_COLUMNS = [
    "Order", "Placed on", "Lot", "Fabric", "Buyer", "Buyer city", "Weight (kg)", "Price per kg (INR)",
    "Amount (INR)", "Platform fee (INR)", "Payout (INR)", "Order status", "Payment", "Payout status",
    "Delivered on", "CO2 avoided (kg)",
]


@router.get("/seller/report.csv")
def seller_report(seller: User = Depends(seller_only), db: Session = Depends(get_db)) -> Response:
    orders = dashboard.seller_orders_for_report(db, seller)
    co2 = dict(db.execute(select(ImpactRecord.order_id, ImpactRecord.co2_avoided_kg).where(
        ImpactRecord.seller_id == seller.id)).all())

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(REPORT_COLUMNS)
    for o in orders:
        writer.writerow([
            o.code, o.placed_at.date().isoformat(), o.listing.code, o.listing.title, o.buyer.name, o.buyer.city,
            f"{o.weight_kg:.2f}", f"{paise_to_rupees(o.price_per_kg_paise):.2f}",
            f"{paise_to_rupees(o.amount_paise):.2f}", f"{paise_to_rupees(o.platform_fee_paise):.2f}",
            f"{paise_to_rupees(o.payout_paise):.2f}", o.status.value, o.payment_status.value,
            o.payout_status.value, o.delivered_at.date().isoformat() if o.delivered_at else "",
            f"{co2[o.id]:.2f}" if o.id in co2 and co2[o.id] else "",
        ])
    # UTF-8 with a BOM so Excel shows names like "Kalaa Bags · Bengaluru" correctly
    body = "﻿" + buf.getvalue()
    filename = f"reweave-report-{utcnow().date().isoformat()}.csv"
    return Response(body, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


# ---------------------------------------------------------------- buyer

@router.get("/buyer/summary", response_model=BuyerSummary)
def buyer_summary(buyer: User = Depends(buyer_only), db: Session = Depends(get_db)) -> BuyerSummary:
    release_expired_reservations(db)
    return dashboard.buyer_summary(db, buyer)


@router.get("/buyer/chart", response_model=list[ChartPoint])
def buyer_chart(buyer: User = Depends(buyer_only), db: Session = Depends(get_db)) -> list[ChartPoint]:
    return dashboard.buyer_chart(db, buyer)


@router.get("/buyer/activity", response_model=list[ActivityItem])
def buyer_activity(buyer: User = Depends(buyer_only), db: Session = Depends(get_db)) -> list[ActivityItem]:
    return dashboard.activity(db, buyer)


# ---------------------------------------------------------------- public

@router.get("/impact", response_model=ImpactReport)
def impact(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ImpactReport:
    return dashboard.impact_report(db, user)


@router.get("/public/stats", response_model=PublicStats)
def public_stats(db: Session = Depends(get_db)) -> PublicStats:
    return dashboard.public_stats(db)
