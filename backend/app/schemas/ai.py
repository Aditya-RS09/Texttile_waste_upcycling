"""Shapes for POST /api/ai/describe.

ListingDraft uses the same field names as ListingIn (schemas/listing.py), so
the frontend can spread the draft straight into the publish request and add
`photoUrl`, `swatch` and `aiDraftToken`.
"""

from decimal import Decimal
from typing import Literal

from pydantic import Field

from app.models import QualityGrade, WeightClass
from app.schemas.base import CamelModel


class DescribeIn(CamelModel):
    """What the factory gives (PPT slide 13): one photo + weight, fibre, colour."""

    photo_url: str
    weight_kg: Decimal = Field(gt=0, le=10000, max_digits=8, decimal_places=2)
    fibre: str = Field(min_length=1, max_length=60)
    colour: str | None = Field(None, max_length=60)


class ListingDraft(CamelModel):
    """What the system produces: a complete, priced listing the seller can edit."""

    title: str
    description: str
    fibre: str
    weave: str | None
    colour: str | None
    weight_kg: float
    weight_class: WeightClass
    gsm: int | None
    quality_grade: QualityGrade
    quality_note: str
    tags: list[str]
    good_for: list[str]
    best_buyers: list[str]
    price_per_kg: float
    price_range: list[float]
    source: Literal["ai", "fallback"]  # "fallback" = rule-based draft (no key / AI failed)
    notice: str | None = None          # shown above the form, e.g. why the fallback was used
    price_adjusted: bool = False       # True when the AI price was clamped by pricing rules


class DraftOut(ListingDraft):
    # signed copy of this draft; send it back as `aiDraftToken` when publishing so the
    # server can tell whether the seller kept the AI's title and description
    draft_token: str
