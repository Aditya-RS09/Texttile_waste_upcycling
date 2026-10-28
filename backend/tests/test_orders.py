"""Placing orders, the lot reservation, expiry and who can see which order.
Runs in simulated payment mode (no Razorpay keys).

Seed facts: lot 1041 is live (AT Garments, 12.5 kg x Rs 195); buyer@reweave.in owns
orders 2291/2280/2274/2259; factory@reweave.in sold 2291 and 2287."""

import threading
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base
from app.models import Listing, ListingStatus, Order, OrderStatus, User, UserRole
from app.services.orders import reserve_listing, utcnow
from tests.conftest import auth_header

BUYER = "buyer@reweave.in"
OTHER_BUYER = "tinythreads@reweave.in"
SELLER = "factory@reweave.in"
ADMIN = "admin@reweave.in"


@pytest.fixture(autouse=True)
def simulated(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_key_id", None)
    monkeypatch.setattr(settings, "razorpay_key_secret", None)


def _buy(client, token, listing_id=1041):
    return client.post("/api/orders", json={"listingId": listing_id}, headers=auth_header(token))


def test_buying_reserves_the_lot_and_opens_checkout(client, seeded):
    res = _buy(client, seeded[BUYER])
    assert res.status_code == 201, res.text
    body = res.json()

    assert body["mode"] == "simulated" and body["keyId"] is None
    assert body["gatewayOrderId"].startswith("sim_order_")
    assert body["amountPaise"] == 243750                      # 12.5 kg x Rs 195, computed on the server
    assert body["prefill"]["email"] == BUYER

    order = body["order"]
    assert (order["status"], order["payment"]) == ("placed", "pending")
    assert (order["amount"], order["platformFee"], order["payout"]) == (2437.5, 121.88, 2315.62)
    assert order["factory"]["name"] == "AT Garments" and order["reservedUntil"]

    lot = client.get("/api/listings/1041", headers=auth_header(seeded[BUYER])).json()
    assert lot["status"] == "reserved"
    browse = client.get("/api/listings", headers=auth_header(seeded[BUYER])).json()
    assert 1041 not in [i["id"] for i in browse["items"]]


def test_second_buyer_gets_409_and_first_buyer_resumes(client, seeded):
    first = _buy(client, seeded[BUYER]).json()
    assert _buy(client, seeded[OTHER_BUYER]).status_code == 409

    again = _buy(client, seeded[BUYER])
    assert again.status_code == 200 and again.json()["resumed"] is True
    assert again.json()["order"]["id"] == first["order"]["id"]
    assert again.json()["gatewayOrderId"] == first["gatewayOrderId"]


def test_order_rules(client, seeded):
    assert _buy(client, seeded[SELLER]).status_code == 403          # sellers don't buy
    assert _buy(client, seeded[BUYER], 99999).status_code == 404
    assert _buy(client, seeded[BUYER], 1038).status_code == 409     # already sold
    assert client.post("/api/orders", json={"listingId": 1041}).status_code == 401


def test_only_one_of_two_simultaneous_buyers_wins(tmp_path):
    """Two real DB sessions race to reserve the same lot at the same moment."""
    engine = create_engine(f"sqlite:///{tmp_path / 'race.db'}", connect_args={"timeout": 10})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        seller = User(role=UserRole.seller, name="S", email="s@x.in", password_hash="x", phone="1", city="C")
        db.add(Listing(id=1, seller=seller, title="Lot", description="A lot of fabric", fibre="Cotton",
                       weight_kg=Decimal("5"), price_per_kg_paise=10000, status=ListingStatus.live))
        db.commit()

    start, results = threading.Barrier(2), []

    def attempt():
        with Session() as db:
            start.wait()
            won = reserve_listing(db, 1)
            db.commit()
            results.append(won)

    threads = [threading.Thread(target=attempt) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == [False, True]
    engine.dispose()


def test_expired_hold_puts_the_lot_back_and_cancels_the_order(client, seeded, db_session):
    order_id = _buy(client, seeded[BUYER]).json()["order"]["id"]
    db_session.get(Listing, 1041).reserved_until = utcnow() - timedelta(minutes=1)
    db_session.commit()

    browse = client.get("/api/listings", headers=auth_header(seeded[OTHER_BUYER])).json()
    assert 1041 in [i["id"] for i in browse["items"]]               # back on sale

    order = client.get(f"/api/orders/{order_id}", headers=auth_header(seeded[BUYER])).json()
    assert (order["status"], order["payment"], order["reservedUntil"]) == ("cancelled", "failed", None)
    assert order["events"][-1]["status"] == "cancelled"
    assert _buy(client, seeded[OTHER_BUYER]).status_code == 201    # someone else can buy it now


def test_orders_are_scoped_to_the_caller(client, seeded):
    ids = lambda token, **p: [o["id"] for o in client.get("/api/orders", params=p, headers=auth_header(token)).json()["items"]]
    assert sorted(ids(seeded[BUYER])) == [2259, 2274, 2280, 2291]
    assert sorted(ids(seeded[SELLER])) == [2287, 2291]
    assert len(ids(seeded[ADMIN])) == 6
    assert ids(seeded[BUYER], status="delivered") == [2291, 2259]   # newest first


def test_order_detail_visibility_and_timeline(client, seeded):
    detail = client.get("/api/orders/2291", headers=auth_header(seeded[SELLER])).json()
    assert detail["code"] == "ORD-2291" and detail["listingTitle"] == "Denim selvedge strips"
    assert [e["status"] for e in detail["events"]] == ["placed", "paid", "picked_up", "in_transit", "delivered"]
    assert detail["razorpayId"] == "pay_Qk8xR2mNvT41Za" and detail["deliveredOn"] == "2026-08-30"

    assert client.get("/api/orders/2291", headers=auth_header(seeded[OTHER_BUYER])).status_code == 404
    assert client.get("/api/orders/2291", headers=auth_header(seeded[ADMIN])).status_code == 200
