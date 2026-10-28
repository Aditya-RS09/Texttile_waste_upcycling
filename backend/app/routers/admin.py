"""Admin tools: verify garment units (the "Verified unit" badge).

    GET   /api/admin/units?verified=true|false    sellers with what's needed to verify them
    PATCH /api/admin/users/{id}/verify {verified}  give or remove the badge (sellers and buyers)

Delivery moves and refunds use PATCH /api/orders/{id}/status, which admins
are allowed to call for any order (see services/order_rules.py).
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db.session import get_db
from app.models import Listing, ListingStatus, Order, OrderStatus, User, UserRole
from app.schemas.base import CamelModel
from app.services.notifications import notify

router = APIRouter(prefix="/admin", tags=["admin"])
admin_only = require_role(UserRole.admin)


class UnitOut(CamelModel):
    id: int
    role: UserRole
    name: str
    contact_person: str | None
    email: str
    phone: str
    city: str
    state: str | None
    business_type: str | None
    gst: str | None
    pickup_address: str | None
    verified: bool
    joined_on: str
    ready_to_verify: bool  # GST and pickup address both filled in
    listings: int
    live_listings: int
    orders_sold: int


class VerifyIn(CamelModel):
    verified: bool


def _unit_out(db: Session, user: User) -> UnitOut:
    listings = db.scalar(select(func.count()).select_from(Listing).where(Listing.seller_id == user.id))
    live = db.scalar(select(func.count()).select_from(Listing).where(
        Listing.seller_id == user.id, Listing.status == ListingStatus.live))
    sold = db.scalar(select(func.count()).select_from(Order).where(
        Order.seller_id == user.id, Order.status.in_([OrderStatus.paid, OrderStatus.picked_up,
                                                     OrderStatus.in_transit, OrderStatus.delivered])))
    return UnitOut(
        id=user.id, role=user.role, name=user.name, contact_person=user.contact_person, email=user.email,
        phone=user.phone, city=user.city, state=user.state, business_type=user.business_type, gst=user.gst,
        pickup_address=user.pickup_address, verified=user.verified,
        joined_on=user.created_at.date().isoformat(),
        ready_to_verify=bool(user.gst and user.pickup_address),
        listings=listings, live_listings=live, orders_sold=sold,
    )


@router.get("/units", response_model=list[UnitOut])
def list_units(
    verified: bool | None = Query(None, description="omit for all units"),
    _admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
) -> list[UnitOut]:
    stmt = select(User).where(User.role == UserRole.seller)
    if verified is not None:
        stmt = stmt.where(User.verified.is_(verified))
    # unverified first, then newest, so the admin's to-do list is at the top
    units = db.scalars(stmt.order_by(User.verified.asc(), User.created_at.desc(), User.id.desc()).limit(200))
    return [_unit_out(db, u) for u in units]


@router.patch("/users/{user_id}/verify", response_model=UnitOut)
def set_verified(
    user_id: int,
    body: VerifyIn,
    _admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
) -> UnitOut:
    user = db.get(User, user_id)
    if user is None or user.role is UserRole.admin:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    if user.verified != body.verified:
        user.verified = body.verified
        if body.verified:
            notify(db, user.id, "account", "✓", "Your account is verified",
                   "Buyers now see the Verified badge on your profile", "ok")
        else:
            notify(db, user.id, "account", "!", "Your Verified badge was removed",
                   "Check your GST number and pickup address in Settings", "warn")
        db.commit()
    return _unit_out(db, user)
