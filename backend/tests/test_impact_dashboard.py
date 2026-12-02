"""Impact records, dashboards, public stats, withdraw and the CSV report.

Expected numbers are worked out by hand from the seed (scripts/seed_data.py):
- AT Garments sold 2291 (delivered, 22 kg, Rs 5,280, payout Rs 5,016, settled) and
  2287 (in transit, 8.4 kg, Rs 1,344, payout Rs 1,276.80); it listed 42.9 kg in August.
- Kalaa Bags bought 2291 + 2259 (delivered: 22 + 9.9 kg), 2280 (picked up, 31 kg, Rs 6,510)
  and 2274 (paid, 18.3 kg, Rs 3,385.50).
"""

import csv
import io
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.core.config import settings
from app.models import ImpactRecord, Order, OrderStatus, ReferencePrice
from app.services.dashboard import last_months
from app.services.orders import utcnow
from app.routers.dashboard import REPORT_COLUMNS
from tests.conftest import auth_header

BUYER, SELLER, ADMIN = "buyer@reweave.in", "factory@reweave.in", "admin@reweave.in"


@pytest.fixture(autouse=True)
def simulated(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_key_id", None)
    monkeypatch.setattr(settings, "razorpay_key_secret", None)


def _get(client, token, path):
    res = client.get(path, headers=auth_header(token))
    assert res.status_code == 200, res.text
    return res.json()


def _deliver_new_order(client, seeded, listing_id=1041) -> int:
    order_id = client.post("/api/orders", json={"listingId": listing_id}, headers=auth_header(seeded[BUYER])).json()["order"]["id"]
    client.post("/api/payments/simulate", json={"orderId": order_id}, headers=auth_header(seeded[BUYER]))
    for who, status in [(SELLER, "picked_up"), (ADMIN, "in_transit"), (ADMIN, "delivered")]:
        assert client.patch(f"/api/orders/{order_id}/status", json={"status": status},
                            headers=auth_header(seeded[who])).status_code == 200
    return order_id


def _months_labels():
    import calendar
    return [calendar.month_abbr[m] for _, m in last_months(utcnow())]


# ------------------------------------------------------------------ impact

def test_one_impact_record_per_delivered_order(client, seeded, db_session):
    count = lambda model, *where: db_session.scalar(select(func.count()).select_from(model).where(*where))
    assert count(ImpactRecord) == count(Order, Order.status == OrderStatus.delivered) == 2   # seeded deliveries

    order_id = _deliver_new_order(client, seeded)
    assert count(ImpactRecord) == count(Order, Order.status == OrderStatus.delivered) == 3
    record = db_session.scalar(select(ImpactRecord).where(ImpactRecord.order_id == order_id))
    assert (record.kg_diverted, record.seller_earned_paise, record.co2_avoided_kg) == (Decimal("12.50"), 231562, 0)


def test_co2_and_savings_appear_once_reference_factors_exist(client, seeded, db_session):
    ref = db_session.get(ReferencePrice, "Cotton")
    ref.co2_factor_kg_per_kg, ref.new_fabric_price_per_kg_paise = Decimal("7.5"), 35000   # sample values
    db_session.commit()

    _deliver_new_order(client, seeded)   # 12.5 kg cotton for Rs 2,437.50; new would cost Rs 4,375
    buyer = _get(client, seeded[BUYER], "/api/buyer/summary")
    assert buyer["co2SavedKg"] == 93.75
    assert buyer["avgSavingPercent"] == 44          # 1,937.50 saved / 4,375
    assert _get(client, seeded[SELLER], "/api/seller/summary")["co2SavedKg"] == 93.75


# ------------------------------------------------------------------ seller dashboard

def test_seller_summary_from_seed(client, seeded):
    s = _get(client, seeded[SELLER], "/api/seller/summary")
    assert s == {
        "wasteSavedKg": 22.0, "wasteSavedThisMonthKg": 0.0, "wasteSavedChangePercent": None,
        "earnedRupees": 5016.0, "earnedThisMonthRupees": 0.0,
        "liveListings": 1, "listingsAddedThisWeek": 0,
        "aiKeptPercent": None, "aiDrafts": 0,                       # no real AI drafts yet: shown as "—"
        "pendingPayout": 1276.8, "withdrawablePayout": 0.0, "upcomingPayout": 1276.8,
        "ordersToPack": 0, "avgPricePerKg": 217.89,                  # Rs 6,624 / 30.4 kg
        "postedThisMonthKg": 0.0, "postedChangePercent": None,
        "co2SavedKg": None,                                          # factors are placeholders
        "profileScore": 88,                                          # 7 of 8 fields (no pickup address)
    }


def test_seller_chart_is_kg_listed_per_month(client, seeded):
    chart = _get(client, seeded[SELLER], "/api/seller/chart")
    assert [p["label"] for p in chart] == _months_labels()
    assert dict((p["label"], p["value"]) for p in chart).get("Aug") == 42.9   # 12.5 + 22 + 8.4


def test_activity_is_the_latest_notifications(client, seeded):
    for who, path in [(SELLER, "/api/seller/activity"), (BUYER, "/api/buyer/activity")]:
        activity = _get(client, seeded[who], path)
        latest = _get(client, seeded[who], "/api/notifications?limit=6")["items"]
        assert 0 < len(activity) <= 6
        assert [(a["icon"], a["text"], a["meta"], a["tone"]) for a in activity] == \
               [(n["icon"], n["text"], n["meta"], n["tone"]) for n in latest]


def test_withdraw_settles_only_delivered_payouts_once(client, seeded):
    seller = auth_header(seeded[SELLER])
    assert client.post("/api/seller/withdraw", headers=seller).status_code == 409   # 2291 already settled, 2287 not delivered

    order_id = _deliver_new_order(client, seeded)
    assert _get(client, seeded[SELLER], "/api/seller/summary")["withdrawablePayout"] == 2315.62

    res = client.post("/api/seller/withdraw", headers=seller).json()
    assert (res["settledRupees"], res["orders"]) == (2315.62, [f"ORD-{order_id}"])
    assert _get(client, seeded[SELLER], "/api/seller/summary")["withdrawablePayout"] == 0.0
    assert client.post("/api/seller/withdraw", headers=seller).status_code == 409
    assert client.post("/api/seller/withdraw", headers=auth_header(seeded[BUYER])).status_code == 403


def test_csv_report_opens_in_excel(client, seeded):
    res = client.get("/api/seller/report.csv", headers=auth_header(seeded[SELLER]))
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    assert res.headers["content-disposition"].startswith('attachment; filename="reweave-report-')
    text = res.content.decode("utf-8")
    assert text.startswith("﻿")                 # BOM: Excel reads UTF-8 correctly

    rows = list(csv.reader(io.StringIO(text.lstrip("﻿"))))
    assert rows[0] == REPORT_COLUMNS
    by_order = {r[0]: dict(zip(rows[0], r)) for r in rows[1:]}
    assert list(by_order) == ["ORD-2287", "ORD-2291"]  # newest first
    assert (by_order["ORD-2291"]["Amount (INR)"], by_order["ORD-2291"]["Payout (INR)"],
            by_order["ORD-2291"]["Delivered on"]) == ("5280.00", "5016.00", "2026-08-30")


# ------------------------------------------------------------------ buyer dashboard

def test_buyer_summary_from_seed(client, seeded):
    b = _get(client, seeded[BUYER], "/api/buyer/summary")
    assert b == {
        "fabricBoughtKg": 31.9, "boughtThisMonthKg": 0.0, "spentRupees": 19234.5,
        "activeOrders": 2, "deliveredThisMonth": 0,
        "savedLots": 0, "savedLotsAvailable": 0,
        "avgSavingPercent": None, "co2SavedKg": None,
        "matchAccuracy": None, "matchRatings": 0,
    }


def test_buyer_chart_is_kg_bought_per_month(client, seeded):
    chart = dict((p["label"], p["value"]) for p in _get(client, seeded[BUYER], "/api/buyer/chart"))
    assert chart.get("Aug") == 62.9 and chart.get("Sep") == 18.3   # 22 + 31 + 9.9 ; 18.3


def test_dashboards_are_role_locked(client, seeded):
    assert client.get("/api/seller/summary", headers=auth_header(seeded[BUYER])).status_code == 403
    assert client.get("/api/buyer/summary", headers=auth_header(seeded[SELLER])).status_code == 403


# ------------------------------------------------------------------ public

def test_public_stats_need_no_login(client, seeded):
    res = client.get("/api/public/stats")
    assert res.status_code == 200
    assert res.json() == {"wasteSavedKg": 31.9, "earnedByFactoriesRupees": 8872.05, "liveListings": 4,
                          "units": 4, "deliveredOrders": 2}


def test_impact_report_is_scoped_to_the_caller(client, seeded):
    """GET /api/impact: only impact records, one per delivered order, scoped by role."""
    seller = _get(client, seeded[SELLER], "/api/impact")
    assert seller["deliveredOrders"] == 1 and seller["kgDiverted"] == 22.0
    assert seller["earnedRupees"] == 5016.0
    assert [r["orderCode"] for r in seller["records"]] == ["ORD-2291"]
    assert seller["byFibre"] == [{"fibre": "Cotton", "kg": 22.0, "orders": 1}]
    assert len(seller["byMonth"]) == 6

    buyer = _get(client, seeded[BUYER], "/api/impact")
    assert buyer["deliveredOrders"] == 2 and buyer["kgDiverted"] == 31.9
    assert sorted(r["orderCode"] for r in buyer["records"]) == ["ORD-2259", "ORD-2291"]

    admin = _get(client, seeded[ADMIN], "/api/impact")
    assert admin["deliveredOrders"] == 2  # every delivered order in the seed

    # reference factors are still the 0 placeholders: say "not available", never 0
    assert seller["co2AvoidedKg"] is None and buyer["buyerSavedRupees"] is None
    assert all(r["co2Kg"] is None for r in buyer["records"])

    assert client.get("/api/impact").status_code == 401


def test_impact_report_grows_with_each_delivery(client, seeded):
    before = _get(client, seeded[SELLER], "/api/impact")
    order_id = _deliver_new_order(client, seeded)
    after = _get(client, seeded[SELLER], "/api/impact")
    assert after["deliveredOrders"] == before["deliveredOrders"] + 1
    assert after["records"][0]["orderId"] == order_id  # newest first
    assert after["kgDiverted"] == round(before["kgDiverted"] + after["records"][0]["kg"], 2)

