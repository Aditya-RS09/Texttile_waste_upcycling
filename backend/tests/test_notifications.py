from datetime import timedelta

import pytest

from app.core.config import settings
from app.models import Listing
from app.services.notifications import rupees
from app.services.orders import utcnow
from tests.conftest import auth_header

BUYER, SELLER, OTHER_BUYER = "buyer@reweave.in", "factory@reweave.in", "tinythreads@reweave.in"


@pytest.fixture(autouse=True)
def simulated(monkeypatch):
    monkeypatch.setattr(settings, "razorpay_key_id", None)
    monkeypatch.setattr(settings, "razorpay_key_secret", None)


def _inbox(client, token, **params):
    return client.get("/api/notifications", params=params, headers=auth_header(token)).json()


def _buy_and_pay(client, seeded):
    order_id = client.post("/api/orders", json={"listingId": 1041}, headers=auth_header(seeded[BUYER])).json()["order"]["id"]
    client.post("/api/payments/simulate", json={"orderId": order_id}, headers=auth_header(seeded[BUYER]))
    return order_id


def test_order_and_payment_events_reach_the_right_people(client, seeded):
    order_id = _buy_and_pay(client, seeded)

    # the seed's activity history is already read, so unread = only what just happened
    seller = _inbox(client, seeded[SELLER], unreadOnly=True)
    assert [n["text"] for n in seller["items"]] == [f"Payment received for ORD-{order_id}", f"New order ORD-{order_id} for L-1041"]
    assert seller["items"][0]["meta"] == "Cotton poplin off-cuts · ₹2,437.50" and seller["unread"] == 2
    assert seller["items"][0]["createdAt"].endswith("Z")

    buyer = _inbox(client, seeded[BUYER], unreadOnly=True)
    assert [n["text"] for n in buyer["items"]] == ["Payment of ₹2,437.50 confirmed"]
    assert _inbox(client, seeded[OTHER_BUYER], unreadOnly=True)["items"] == []   # nobody else sees them


def test_failed_payment_and_expiry_are_announced(client, seeded, db_session):
    order_id = client.post("/api/orders", json={"listingId": 1041}, headers=auth_header(seeded[BUYER])).json()["order"]["id"]
    client.post("/api/payments/simulate", json={"orderId": order_id, "outcome": "failure"}, headers=auth_header(seeded[BUYER]))
    assert f"Payment failed for ORD-{order_id}" in [n["text"] for n in _inbox(client, seeded[BUYER])["items"]]

    db_session.get(Listing, 1041).reserved_until = utcnow() - timedelta(minutes=1)
    db_session.commit()
    client.get("/api/listings", headers=auth_header(seeded[OTHER_BUYER]))  # triggers the release
    assert f"ORD-{order_id} cancelled: payment not received in time" in [n["text"] for n in _inbox(client, seeded[BUYER])["items"]]
    assert "L-1041 is back on sale" in [n["text"] for n in _inbox(client, seeded[SELLER])["items"]]


def test_mark_read_by_id_and_all(client, seeded):
    _buy_and_pay(client, seeded)
    items = _inbox(client, seeded[SELLER])["items"]
    buyer_ids = [n["id"] for n in _inbox(client, seeded[BUYER])["items"]]

    # marking someone else's id does nothing; marking my own clears it
    res = client.post("/api/notifications/read", json={"ids": [items[0]["id"], *buyer_ids]}, headers=auth_header(seeded[SELLER]))
    assert res.json() == {"unread": 1}
    assert _inbox(client, seeded[BUYER])["unread"] == 1
    assert len(_inbox(client, seeded[SELLER], unreadOnly=True)["items"]) == 1

    assert client.post("/api/notifications/read", json={}, headers=auth_header(seeded[SELLER])).json() == {"unread": 0}


def test_needs_login(client, seeded):
    assert client.get("/api/notifications").status_code == 401


@pytest.mark.parametrize("paise, text", [
    (528000, "₹5,280"), (243750, "₹2,437.50"), (10000000, "₹1,00,000"), (12345678900, "₹12,34,56,789"), (9900, "₹99"),
])
def test_rupee_formatting_uses_indian_grouping(paise, text):
    assert rupees(paise) == text
