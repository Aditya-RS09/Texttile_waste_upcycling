"""My profile: the Settings page, "Complete profile" and "Match preferences".

    PATCH /api/users/me   only the fields sent are changed; returns the user with profileScore

Role rules:
- GST and pickup address are for garment units (sellers) only.
- Interests (matching) are for buyers only.
- A verified unit that changes its GST number loses the badge until an admin
  re-checks it (admins are notified).
Email, role and verification can't be changed here.
"""

import re

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import Field, field_validator
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models import User, UserRole
from app.schemas.auth import UserOut
from app.schemas.base import CamelModel
from app.schemas.listing import _clean_tags
from app.services.notifications import notify, notify_admins

router = APIRouter(prefix="/users", tags=["users"])

GST_PATTERN = r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$"  # 15-char Indian GSTIN


class ProfileUpdate(CamelModel):
    name: str | None = Field(None, min_length=1, max_length=120)
    contact_person: str | None = Field(None, max_length=120)
    phone: str | None = Field(None, pattern=r"^[0-9+\s-]{10,15}$")
    city: str | None = Field(None, min_length=1, max_length=120)
    state: str | None = Field(None, max_length=60)
    business_type: str | None = Field(None, min_length=1, max_length=120)
    gst: str | None = Field(None, max_length=15)
    pickup_address: str | None = Field(None, max_length=500)
    interests: list[str] | None = Field(None, max_length=12)

    @field_validator("contact_person", "state", "gst", "pickup_address", mode="before")
    @classmethod
    def blank_means_clear(cls, v):
        return None if isinstance(v, str) and not v.strip() else v

    @field_validator("gst")
    @classmethod
    def gst_format(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip().upper()
        if not re.fullmatch(GST_PATTERN, v):
            raise ValueError("Enter a valid 15-character GSTIN, e.g. 33AACCG1234F1Z5.")
        return v

    @field_validator("interests")
    @classmethod
    def tidy_interests(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else _clean_tags(v)


# fields that can't be blanked once set (signup requires them)
_REQUIRED = {"name", "phone", "city", "business_type"}


@router.patch("/me", response_model=UserOut)
def update_me(body: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
    changes = body.model_dump(exclude_unset=True)
    blanked = sorted(k for k in _REQUIRED & changes.keys() if changes[k] is None)
    if blanked:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"These fields can't be empty: {', '.join(blanked)}.")
    if user.role is not UserRole.seller and ({"gst", "pickup_address"} & changes.keys()):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Only garment units have a GST number and pickup address.")
    if user.role is not UserRole.buyer and "interests" in changes:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Fabric interests are for buyers.")

    gst_changed = "gst" in changes and changes["gst"] != user.gst
    for field, value in changes.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(user, field, value if value is not None or field not in ("interests",) else [])

    if gst_changed and user.verified:
        user.verified = False
        notify(db, user.id, "account", "!", "Verification paused while we check your new GST number",
               "You'll be notified when it's verified again", "warn")
        notify_admins(db, "verify", "✓", f"{user.name} changed their GST number", "Re-check and verify the unit", "warn")
    db.commit()
    db.refresh(user)
    return user
