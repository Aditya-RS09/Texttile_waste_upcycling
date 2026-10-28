from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ListingStatus, QualityGrade, WeightClass, db_enum
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class Listing(TimestampMixin, Base):
    """One lot of fabric scrap. Shown as "L-<id>" in the UI."""

    __tablename__ = "listings"

    id: Mapped[int] = mapped_column(primary_key=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    fibre: Mapped[str] = mapped_column(String(60), index=True)
    weave: Mapped[str | None] = mapped_column(String(60))
    colour: Mapped[str | None] = mapped_column(String(60))
    swatch_hex: Mapped[str | None] = mapped_column(String(7))  # dominant colour, e.g. "#A8C4E0"

    weight_kg: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    weight_class: Mapped[WeightClass | None] = mapped_column(db_enum(WeightClass, "weight_class"))
    gsm: Mapped[int | None]
    quality_grade: Mapped[QualityGrade | None] = mapped_column(db_enum(QualityGrade, "quality_grade"))
    quality_note: Mapped[str | None] = mapped_column(String(120))

    # money in paise (₹195/kg -> 19500)
    price_per_kg_paise: Mapped[int]
    price_min_paise: Mapped[int | None]
    price_max_paise: Mapped[int | None]

    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    good_for: Mapped[list[str]] = mapped_column(JSON, default=list)
    best_buyers: Mapped[list[str]] = mapped_column(JSON, default=list)

    status: Mapped[ListingStatus] = mapped_column(
        db_enum(ListingStatus, "listing_status"), default=ListingStatus.draft, index=True
    )
    reserved_until: Mapped[datetime | None] = mapped_column(DateTime)  # payment window

    views: Mapped[int] = mapped_column(default=0)
    saves: Mapped[int] = mapped_column(default=0)  # keep in sync with saved_listings

    # what the AI first suggested, and whether the seller published it unedited
    ai_raw: Mapped[dict | None] = mapped_column(JSON)
    ai_kept: Mapped[bool | None]

    seller: Mapped["User"] = relationship(back_populates="listings")
    photos: Mapped[list["ListingPhoto"]] = relationship(
        back_populates="listing", cascade="all, delete-orphan", order_by="ListingPhoto.id"
    )

    @property
    def code(self) -> str:
        return f"L-{self.id}"


class ListingPhoto(Base):
    __tablename__ = "listing_photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), index=True
    )
    url: Mapped[str] = mapped_column(String(500))
    is_primary: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    listing: Mapped[Listing] = relationship(back_populates="photos")


class SavedListing(Base):
    """A buyer's ♡ on a lot."""

    __tablename__ = "saved_listings"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    listing_id: Mapped[int] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class MatchFeedback(Base):
    """A buyer's 👍/👎 on a "Matched for you" lot. Backs the "% of matches rated useful" figure."""

    __tablename__ = "match_feedback"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"), primary_key=True)
    useful: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
