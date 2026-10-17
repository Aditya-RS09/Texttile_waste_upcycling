from typing import TYPE_CHECKING

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import UserRole, db_enum
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.listing import Listing


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    role: Mapped[UserRole] = mapped_column(db_enum(UserRole, "user_role"), index=True)

    name: Mapped[str] = mapped_column(String(120))  # unit / brand name shown everywhere
    contact_person: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True)  # stored lower-case
    password_hash: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(20))
    city: Mapped[str] = mapped_column(String(120))
    state: Mapped[str | None] = mapped_column(String(60))  # used by matching (same-state bonus)
    business_type: Mapped[str | None] = mapped_column(String(120))

    # sellers: needed for the "Verified unit" badge and a 100% profile score
    gst: Mapped[str | None] = mapped_column(String(15))
    pickup_address: Mapped[str | None] = mapped_column(Text)

    # buyers: tags they want, e.g. ["cotton", "canvas"], used by "Matched for you"
    interests: Mapped[list[str]] = mapped_column(JSON, default=list)

    verified: Mapped[bool] = mapped_column(default=False)

    listings: Mapped[list["Listing"]] = relationship(back_populates="seller")
