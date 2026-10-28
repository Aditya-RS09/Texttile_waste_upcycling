"""The 🔔 dropdown and the dashboards' "Recent activity".

    GET  /api/notifications?unreadOnly=&limit=   -> {items, unread}
    POST /api/notifications/read {ids?}         -> marks those (or all) read, returns {unread}
"""

from datetime import timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models import Notification, User
from app.schemas.base import CamelModel

router = APIRouter(prefix="/notifications", tags=["notifications"])


class NotificationOut(CamelModel):
    id: int
    kind: str
    icon: str
    text: str
    meta: str | None
    tone: str
    is_read: bool
    created_at: str  # ISO 8601 UTC, e.g. "2026-10-28T09:15:00Z"


class NotificationList(CamelModel):
    items: list[NotificationOut]
    unread: int


class MarkReadIn(CamelModel):
    ids: list[int] | None = None  # omit to mark everything read


class UnreadOut(CamelModel):
    unread: int


def _unread(db: Session, user: User) -> int:
    return db.scalar(select(func.count()).select_from(Notification).where(
        Notification.user_id == user.id, Notification.is_read.is_(False)))


@router.get("", response_model=NotificationList)
def list_notifications(
    unread_only: bool = Query(False, alias="unreadOnly"),
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationList:
    stmt = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    rows = db.scalars(stmt.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit)).all()
    items = [
        NotificationOut(
            id=n.id, kind=n.kind, icon=n.icon, text=n.text, meta=n.meta, tone=n.tone, is_read=n.is_read,
            created_at=n.created_at.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z"),
        )
        for n in rows
    ]
    return NotificationList(items=items, unread=_unread(db, user))


@router.post("/read", response_model=UnreadOut)
def mark_read(body: MarkReadIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UnreadOut:
    stmt = update(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False))
    if body.ids is not None:
        stmt = stmt.where(Notification.id.in_(body.ids))  # other users' ids simply match nothing
    db.execute(stmt.values(is_read=True))
    db.commit()
    return UnreadOut(unread=_unread(db, user))
