import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models import Listing, ListingStatus, Notification, Order, OrderStatus, Payment, User, UserRole
from app.services.orders import OrderError, apply_gateway_payment, place_order


def test_concurrent_reservation_and_capture(tmp_path, monkeypatch):
    # The MySQL check opts into a migrated, disposable database. The default suite uses a temporary file.
    mysql_url = os.getenv("REWEAVE_TEST_MYSQL_URL")
    engine = create_engine(mysql_url or f"sqlite:///{tmp_path / 'checkout.db'}")
    if not mysql_url:
        Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    suffix = uuid4().hex[:12]
    gateway_order = f"order_{suffix}"
    gateway_payment = f"pay_{suffix}"
    monkeypatch.setattr("app.services.payments.create_gateway_order", lambda *args, **kwargs: gateway_order)

    def account(role, name):
        return User(role=role, name=name, email=f"{name}-{suffix}@example.com",
                    password_hash="unused", phone="1", city="Test")

    try:
        with Session.begin() as db:
            seller = account(UserRole.seller, "seller")
            buyers = [account(UserRole.buyer, name) for name in ("buyer-one", "buyer-two")]
            lot = Listing(seller=seller, title=f"Concurrent test lot {suffix}", description="Test fabric",
                          fibre="Cotton", weight_kg=Decimal("2"), price_per_kg_paise=15000,
                          status=ListingStatus.live)
            db.add_all([lot, *buyers])
            db.flush()
            lot_id, buyer_ids = lot.id, [buyer.id for buyer in buyers]

        reservation = Barrier(2)

        def buy(buyer_id):
            with Session() as db:
                buyer = db.get(User, buyer_id)
                reservation.wait(timeout=10)
                try:
                    order, _, _ = place_order(db, buyer, lot_id)
                    return order.id
                except OrderError as exc:
                    assert exc.status_code == 409
                    return None

        with ThreadPoolExecutor(max_workers=2) as threads:
            order_ids = [order_id for order_id in threads.map(buy, buyer_ids) if order_id]
        assert len(order_ids) == 1
        order_id = order_ids[0]

        confirmation = Barrier(2)

        def capture(source):
            with Session() as db:
                payment = db.scalar(select(Payment).where(Payment.order_id == order_id))
                confirmation.wait(timeout=10)
                order = apply_gateway_payment(db, payment, {
                    "id": gateway_payment, "order_id": gateway_order, "amount": 30000,
                    "currency": "INR", "status": "captured", "method": "upi",
                }, gateway_payment, **source)
                return order.status

        with ThreadPoolExecutor(max_workers=2) as threads:
            states = list(threads.map(capture, [{"signature": "verified"}, {"raw_event": {"event": "payment.captured"}}]))
        assert states == [OrderStatus.paid, OrderStatus.paid]

        with Session() as db:
            order = db.get(Order, order_id)
            assert order.listing.status is ListingStatus.sold
            assert [event.status for event in order.events].count(OrderStatus.paid) == 1
            notices = db.scalars(select(Notification).where(Notification.user_id == order.seller_id)).all()
            assert [notice.text for notice in notices].count(f"Payment received for {order.code}") == 1
    finally:
        engine.dispose()
