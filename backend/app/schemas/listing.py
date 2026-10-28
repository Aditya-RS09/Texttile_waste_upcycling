"""Listing request/response shapes.

`ListingOut` mirrors one entry of flow/src/data/listings.js (same camelCase
field names), so the React ListingCard keeps working, plus a few extras:
`code`, `photoUrl`, `thumbUrl`, `isSaved`, `isMine`.
Prices go out in rupees (floats); the database keeps paise.
"""

from decimal import Decimal
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.models import ListingStatus, QualityGrade, WeightClass
from app.schemas.base import CamelModel

SortOption = Literal["newest", "price_asc", "price_desc", "heaviest"]


def _clean_tags(values: list[str]) -> list[str]:
    """Trim, lower-case and de-duplicate, keeping the order the seller typed."""
    seen: list[str] = []
    for v in values:
        tag = v.strip().lower()[:40]
        if tag and tag not in seen:
            seen.append(tag)
    return seen


class FactoryOut(CamelModel):
    id: int
    name: str
    city: str
    state: str | None = None
    verified: bool


class ListingOut(CamelModel):
    id: int
    code: str  # "L-1041", what the UI prints
    title: str
    description: str
    fibre: str
    weave: str | None
    colour: str | None
    swatch: str | None
    weight_kg: float
    weight_class: WeightClass | None
    gsm: int | None
    quality_grade: QualityGrade | None
    quality_note: str | None
    price_per_kg: float
    price_range: list[float] | None
    total_price: float  # weight × price, rounded to whole rupees for display only
    tags: list[str]
    good_for: list[str]
    best_buyers: list[str]
    status: ListingStatus
    views: int
    saves: int
    ai_kept: bool | None
    photo_url: str | None
    thumb_url: str | None
    factory: FactoryOut
    posted_on: str
    is_saved: bool = False
    is_mine: bool = False


class ListingPage(CamelModel):
    items: list[ListingOut]
    total: int
    page: int
    page_size: int
    pages: int


class _ListingFields(CamelModel):
    """Shared validation for create and update. Every field optional here;
    ListingIn makes the essential ones required."""

    title: str | None = Field(None, min_length=3, max_length=160)
    description: str | None = Field(None, min_length=10, max_length=4000)
    fibre: str | None = Field(None, min_length=1, max_length=60)
    weave: str | None = Field(None, max_length=60)
    colour: str | None = Field(None, max_length=60)
    swatch: str | None = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    weight_kg: Decimal | None = Field(None, gt=0, le=10000, max_digits=8, decimal_places=2)
    weight_class: WeightClass | None = None
    gsm: int | None = Field(None, ge=10, le=2000)
    quality_grade: QualityGrade | None = None
    quality_note: str | None = Field(None, max_length=120)
    price_per_kg: Decimal | None = Field(None, gt=0, le=100000, max_digits=8, decimal_places=2)
    price_range: tuple[Decimal, Decimal] | None = None
    tags: list[str] | None = Field(None, max_length=12)
    good_for: list[str] | None = Field(None, max_length=12)
    best_buyers: list[str] | None = Field(None, max_length=12)
    photo_url: str | None = None

    @field_validator("tags", "good_for", "best_buyers")
    @classmethod
    def clean_lists(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else _clean_tags(v)

    @field_validator("price_range")
    @classmethod
    def range_in_order(cls, v):
        if v is not None and (v[0] <= 0 or v[0] > v[1]):
            raise ValueError("priceRange must be [low, high] with 0 < low <= high.")
        return v


class ListingIn(_ListingFields):
    """POST /api/listings. The seller publishes (or saves as draft) the
    edited AI draft. The photo must already be uploaded via /api/uploads/photo."""

    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10, max_length=4000)
    fibre: str = Field(min_length=1, max_length=60)
    weight_kg: Decimal = Field(gt=0, le=10000, max_digits=8, decimal_places=2)
    price_per_kg: Decimal = Field(gt=0, le=100000, max_digits=8, decimal_places=2)
    photo_url: str
    status: Literal["draft", "live"] = "live"
    # the draftToken from /api/ai/describe, if the seller generated a draft;
    # lets the server record whether the AI's title + description were kept
    ai_draft_token: str | None = Field(None, max_length=20000)


class ListingUpdate(_ListingFields):
    """PATCH /api/listings/{id}. Only the fields sent are changed."""

    status: Literal["draft", "live"] | None = None

    @model_validator(mode="after")
    def not_empty(self):
        if not self.model_fields_set:
            raise ValueError("Send at least one field to change.")
        return self


class SaveOut(CamelModel):
    saved: bool
    saves: int


class MatchedListingOut(ListingOut):
    match_score: float          # 0..1 (services/matching.py)
    match_reasons: list[str]    # e.g. ["cotton", "bag makers", "same state"]
    my_feedback: bool | None    # this buyer's 👍 (True) / 👎 (False), if given


class MatchedPage(CamelModel):
    items: list[MatchedListingOut]
    based_on: list[str]   # the buyer's interests ("Based on cotton · canvas")
    fallback: bool        # nothing matched -> these are simply the newest lots


class MatchFeedbackIn(CamelModel):
    useful: bool


class MatchFeedbackOut(CamelModel):
    useful: bool
    match_accuracy: int | None  # % of this buyer's rated matches marked useful
