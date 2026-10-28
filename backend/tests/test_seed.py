from sqlalchemy import func, select

from app.models import Listing, ListingStatus, Order, User
from scripts.seed import seed
from scripts.seed_data import DEMO_PASSWORD


def test_seed_loads_demo_data(db_session):
    seed(db_session)
    db_session.commit()

    assert db_session.scalar(select(func.count()).select_from(User)) == 8
    assert db_session.scalar(select(func.count()).select_from(Listing)) == 10
    assert db_session.scalar(select(func.count()).select_from(Order)) == 6


def test_demo_seller_owns_its_lots_and_orders(db_session):
    """The React demo showed an empty seller dashboard ("AT Garments" vs "Gupta Garments").
    In the database, lots and orders are linked by id, so the demo seller sees them."""
    seed(db_session)
    db_session.commit()

    seller = db_session.scalar(select(User).where(User.email == "factory@reweave.in"))
    listing_ids = {l.id for l in seller.listings}
    order_ids = set(db_session.scalars(select(Order.id).where(Order.seller_id == seller.id)))

    assert listing_ids == {1041, 1038, 1035}
    assert order_ids == {2291, 2287}


def test_listing_status_follows_its_order(db_session):
    seed(db_session)
    db_session.commit()

    assert db_session.get(Listing, 1029).status is ListingStatus.sold      # order picked up
    assert db_session.get(Listing, 1024).status is ListingStatus.reserved  # order awaiting payment
    assert db_session.get(Listing, 1041).status is ListingStatus.live      # no order


def test_order_money_in_paise(db_session):
    seed(db_session)
    db_session.commit()

    order = db_session.get(Order, 2291)  # 22 kg × ₹240, 5% fee
    assert (order.amount_paise, order.platform_fee_paise, order.payout_paise) == (528000, 26400, 501600)
    assert [e.status.value for e in order.events] == ["placed", "paid", "picked_up", "in_transit", "delivered"]


def test_demo_accounts_can_log_in(client, db_session):
    seed(db_session)
    db_session.commit()

    res = client.post("/api/auth/login", json={"email": "factory@reweave.in", "password": DEMO_PASSWORD})
    assert res.status_code == 200
    assert res.json()["user"]["name"] == "AT Garments"
    assert res.json()["user"]["joinedOn"] == "2026-01-14"


def test_demo_extras_add_live_lots_with_sane_prices(db_session):
    """`python -m scripts.seed` also loads EXTRA_LISTINGS so Browse isn't sparse in the demo."""
    from sqlalchemy import func, select

    from app.models import Listing, ListingStatus
    from app.services.pricing import GRADE_MULTIPLIER, profile_for
    from scripts.seed import seed
    from scripts.seed_data import EXTRA_LISTINGS, LISTINGS

    seed(db_session, extras=True)
    db_session.commit()
    assert db_session.scalar(select(func.count()).select_from(Listing)) == len(LISTINGS) + len(EXTRA_LISTINGS)
    for item in EXTRA_LISTINGS:
        lot = db_session.get(Listing, item["id"])
        assert lot.status is ListingStatus.live
        low, high = item["price_range"]
        assert low <= item["price_per_kg"] <= high
        # within the AI guardrail band (0.5x-1.75x of base x grade), like a real post would be
        base = float(profile_for(item["fibre"]).base_price_rupees) * float(GRADE_MULTIPLIER[item["grade"]])
        assert 0.5 * base <= item["price_per_kg"] <= 1.75 * base, item["title"]
