"""Load the demo data into the database.

    python -m scripts.seed           # only if the database is empty
    python -m scripts.seed --reset   # wipe EVERY table first, then load

Run `alembic upgrade head` before this, so the tables exist.
Every demo account uses the password from seed_data.DEMO_PASSWORD.
"""

import argparse
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import (
    Listing,
    ListingStatus,
    Order,
    OrderEvent,
    OrderStatus,
    Payment,
    PaymentStatus,
    PayoutStatus,
    QualityGrade,
    ReferencePrice,
    User,
    UserRole,
    WeightClass,
)
from app.services.money import order_amounts, rupees_to_paise
from app.services.pricing import DEFAULT_PROFILES, OTHER_PROFILE
from scripts.seed_data import DEMO_PASSWORD, LISTINGS, ORDERS, USERS

REFERENCE_SOURCE_TBD = (
    "PLACEHOLDER: scrap price from the Review-1 demo lots; new-fabric price and CO2 "
    "factor need a cited source before the viva"
)

# the happy path an order moves along; used to back-fill its timeline
STATUS_FLOW = [
    OrderStatus.placed,
    OrderStatus.paid,
    OrderStatus.picked_up,
    OrderStatus.in_transit,
    OrderStatus.delivered,
]
EVENT_NOTES = {
    OrderStatus.placed: "Order placed, awaiting payment",
    OrderStatus.paid: "Payment verified (Razorpay)",
    OrderStatus.picked_up: "Picked up by delivery partner",
    OrderStatus.in_transit: "In transit",
    OrderStatus.delivered: "Delivered to buyer",
}


def _day(iso_date: str) -> datetime:
    return datetime.fromisoformat(iso_date).replace(hour=10)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)  # stored as naive UTC


def wipe(db: Session) -> None:
    for table in reversed(Base.metadata.sorted_tables):  # children before parents
        db.execute(table.delete())


def seed(db: Session) -> None:
    password_hash = hash_password(DEMO_PASSWORD)  # hash once: bcrypt is slow on purpose

    users: dict[str, User] = {}
    for u in USERS:
        joined = _day(u["joined"])
        user = User(
            role=UserRole(u["role"]),
            name=u["name"],
            contact_person=u.get("contact_person"),
            email=u["email"],
            password_hash=password_hash,
            phone=u["phone"],
            city=u["city"],
            state=u.get("state"),
            business_type=u.get("business_type"),
            gst=u.get("gst"),
            interests=u.get("interests", []),
            verified=u["verified"],
            created_at=joined,
            updated_at=joined,
        )
        db.add(user)
        users[u["key"]] = user

    listings: dict[int, Listing] = {}
    for item in LISTINGS:
        posted = _day(item["posted"])
        low, high = item["price_range"]
        listing = Listing(
            id=item["id"],
            seller=users[item["seller"]],
            title=item["title"],
            description=item["description"],
            fibre=item["fibre"],
            weave=item["weave"],
            colour=item["colour"],
            swatch_hex=item["swatch"],
            weight_kg=Decimal(str(item["weight_kg"])),
            weight_class=WeightClass(item["weight_class"]),
            gsm=item["gsm"],
            quality_grade=QualityGrade(item["grade"]),
            quality_note=item["quality_note"],
            price_per_kg_paise=rupees_to_paise(item["price_per_kg"]),
            price_min_paise=rupees_to_paise(low),
            price_max_paise=rupees_to_paise(high),
            tags=item["tags"],
            good_for=item["good_for"],
            best_buyers=item["best_buyers"],
            status=ListingStatus.live,
            views=item["views"],
            saves=item["saves"],
            ai_kept=item["ai_kept"],
            created_at=posted,
            updated_at=posted,
        )
        db.add(listing)
        listings[item["id"]] = listing

    for o in ORDERS:
        listing = listings[o["listing"]]
        status = OrderStatus(o["status"])
        placed = _day(o["placed"])
        reached = STATUS_FLOW[: STATUS_FLOW.index(status) + 1]
        amount, fee, payout = order_amounts(
            listing.weight_kg, listing.price_per_kg_paise, settings.platform_fee_percent
        )
        delivered_at = _day(o["delivered"]) if o["delivered"] else None

        order = Order(
            id=o["id"],
            listing=listing,
            buyer=users[o["buyer"]],
            seller=listing.seller,
            weight_kg=listing.weight_kg,
            price_per_kg_paise=listing.price_per_kg_paise,
            amount_paise=amount,
            platform_fee_paise=fee,
            payout_paise=payout,
            status=status,
            payment_status=PaymentStatus(o["payment"]),
            payout_status=PayoutStatus.settled if delivered_at else PayoutStatus.pending,
            method=o["method"],
            placed_at=placed,
            paid_at=placed + timedelta(minutes=5) if OrderStatus.paid in reached else None,
            picked_up_at=placed + timedelta(days=1) if OrderStatus.picked_up in reached else None,
            delivered_at=delivered_at,
            created_at=placed,
            updated_at=placed,
        )
        db.add(order)

        for i, step in enumerate(reached):
            when = delivered_at if step is OrderStatus.delivered else placed + timedelta(days=i)
            order.events.append(OrderEvent(status=step, note=EVENT_NOTES[step], created_at=when))

        if o["razorpay_id"]:
            order.payments.append(
                Payment(
                    razorpay_order_id=f"order_seed_{o['id']}",
                    razorpay_payment_id=o["razorpay_id"],
                    amount_paise=amount,
                    status=PaymentStatus.paid,
                    method=o["method"],
                )
            )

        # the lot leaves the market as soon as someone is paying for it
        if status is OrderStatus.placed:
            listing.status = ListingStatus.reserved
            listing.reserved_until = _utcnow() + timedelta(minutes=15)
        else:
            listing.status = ListingStatus.sold

    # Reference prices: the grade-B scrap price comes from services/pricing.py so there is
    # one source of truth. New-fabric price and CO2 factor stay 0 until a cited source is
    # supplied; the dashboards show "not available" for 0 rather than an invented number.
    for profile in [*DEFAULT_PROFILES.values(), OTHER_PROFILE]:
        db.add(
            ReferencePrice(
                fibre=profile.name,
                base_scrap_price_per_kg_paise=profile.base_price_rupees * 100,
                new_fabric_price_per_kg_paise=0,
                co2_factor_kg_per_kg=Decimal("0"),
                source=REFERENCE_SOURCE_TBD,
            )
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reset", action="store_true", help="delete ALL rows in every table first")
    args = parser.parse_args()

    print(f"Database: {engine.url.render_as_string(hide_password=True)}")
    with SessionLocal() as db:
        has_data = db.scalar(select(User.id).limit(1)) is not None
        if has_data and not args.reset:
            print("The database already has data. Re-run with --reset to wipe it and reseed.")
            sys.exit(1)
        if args.reset:
            wipe(db)
        seed(db)
        db.commit()

    print(f"Seeded {len(USERS)} users, {len(LISTINGS)} listings, {len(ORDERS)} orders.")
    print(f"Demo logins (password {DEMO_PASSWORD!r}):")
    for u in USERS:
        print(f"  {u['role']:<6}  {u['email']:<24}  {u['name']}")


if __name__ == "__main__":
    main()
