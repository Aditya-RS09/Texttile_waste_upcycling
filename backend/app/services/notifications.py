"""Notifications: the 🔔 count and the "Recent activity" cards.

Same shape as SELLER_ACTIVITY / BUYER_ACTIVITY in flow/src/data/dashboard.js
({icon, text, meta, tone}); the frontend turns createdAt into "2h ago".

notify() only adds rows to the session; the caller's commit saves them together
with the change they describe, so there is never a notification for something
that was rolled back.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Notification, Order, User, UserRole
from app.services.money import paise_to_rupees


def notify(db: Session, user_id: int, kind: str, icon: str, text: str, meta: str | None = None, tone: str = "") -> None:
    db.add(Notification(user_id=user_id, kind=kind, icon=icon, text=text[:255],
                        meta=meta[:255] if meta else None, tone=tone))


def notify_admins(db: Session, kind: str, icon: str, text: str, meta: str | None = None, tone: str = "") -> None:
    for admin_id in db.scalars(select(User.id).where(User.role == UserRole.admin)):
        notify(db, admin_id, kind, icon, text, meta, tone)


def rupees(paise: int) -> str:
    """Rs 5280 -> '₹5,280'; Rs 2437.5 -> '₹2,437.50' (Indian digit grouping)."""
    value = paise_to_rupees(paise)
    whole, frac = divmod(round(value * 100), 100)
    s = str(whole)
    if len(s) > 3:  # 1234567 -> 12,34,567
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        s = ",".join([head, *groups, tail]) if head else ",".join([*groups, tail])
    return f"₹{s}" + (f".{frac:02d}" if frac else "")


def order_line(order: Order) -> str:
    """'Denim selvedge strips · ₹5,280' — the meta line most order notifications share."""
    return f"{order.listing.title} · {rupees(order.amount_paise)}"
