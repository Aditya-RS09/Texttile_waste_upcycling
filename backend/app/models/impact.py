from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin


class ImpactRecord(Base):
    """Exactly one row per delivered order (PPT slide 15: "1 impact record per order")."""

    __tablename__ = "impact_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), unique=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    kg_diverted: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    co2_avoided_kg: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    seller_earned_paise: Mapped[int]
    buyer_saved_paise: Mapped[int]  # vs buying the same kg of new fabric

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # read-only convenience for the Impact pages (order code, lot title, fibre); not a new column
    order: Mapped["Order"] = relationship()  # noqa: F821  (resolved by name in the model registry)


class ReferencePrice(TimestampMixin, Base):
    """Per-fibre numbers behind pricing guardrails, "% saved vs new fabric" and CO2.

    Fill `source` with the study / market reference you took the numbers from,
    since the examiners will ask where they come from.
    """

    __tablename__ = "reference_prices"

    fibre: Mapped[str] = mapped_column(String(60), primary_key=True)
    base_scrap_price_per_kg_paise: Mapped[int]
    new_fabric_price_per_kg_paise: Mapped[int]
    co2_factor_kg_per_kg: Mapped[Decimal] = mapped_column(Numeric(6, 2))
    source: Mapped[str | None] = mapped_column(String(255))
