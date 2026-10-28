"""Photo + three basics -> a complete listing draft (PPT slide 13).

    describe()
      |- no OPENAI_API_KEY ............................. rule-based draft + notice
      |- OpenAI vision call (structured output, timeout)
      |     |- error / timeout / refusal ............... rule-based draft + notice
      |     '- AIListingDraft -> tidy -> price clamped by services/pricing.py
      '- ListingDraft (schemas/ai.py), source = "ai" | "fallback"

The seller's own fibre and colour always win over the model's reading: they
are facts the seller typed. The model fills in everything else.
SDK usage (openai v3): client.responses.parse(..., text_format=Model) and
response.output_parsed; images go in as base64 data URLs (checked in Context7).
"""

import base64
import logging
from decimal import Decimal
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.schemas.ai import ListingDraft
from app.services.money import paise_to_rupees
from app.services.pricing import profile_for, suggest_price
from app.services.storage import read_photo

log = logging.getLogger("reweave.ai")

NOTICE_NO_KEY = (
    "AI is switched off on this server, so we filled in a starter draft from your details. "
    "Check every field before publishing."
)
NOTICE_FAILED = (
    "The AI didn't answer in time, so we filled in a starter draft from your details. "
    "Check every field, or try generating again."
)
NOTICE_PRICE = "The AI's price was outside the usual range for this fibre and grade, so we adjusted it."

INSTRUCTIONS = """\
You write listings for Reweave, an Indian B2B marketplace where small garment units sell
fabric off-cuts (scrap) to bag makers, toy makers, artisans and students.
Look at the photo and the seller's details and describe the lot honestly:
- Only state what the photo or the seller's details support. Never invent defects, brands,
  certifications or exact measurements.
- title: 3-8 words, like "Cotton poplin off-cuts" or "Denim selvedge strips".
- description: 1-2 plain sentences (max 40 words) on colour, weave/texture, piece size and condition.
- quality_grade: A = clean, uniform, large usable pieces; B = clean but mixed sizes or minor flaws;
  C = small pieces, marks or very irregular.
- weight_class is the fabric's weight (Light < 120 gsm, Medium 120-250, Heavy > 250), not the lot's weight.
- tags: 3-6 lowercase search words. good_for: 3-4 things a buyer could make. best_buyers: 2-3 buyer types.
- price_per_kg_inr: a fair price in Indian rupees per kg for this scrap lot. The grade-B reference
  price for this fibre is given; stay near it unless the photo clearly justifies otherwise.
"""


class AIListingDraft(BaseModel):
    """The JSON schema the model must fill (OpenAI structured output)."""

    title: str = Field(description="3-8 words")
    description: str = Field(description="1-2 sentences, max 40 words")
    weave: str | None = Field(description="e.g. Poplin, Twill, Single jersey, Canvas; null if unclear")
    colour: str = Field(description="main colour(s) as seen in the photo")
    weight_class: Literal["Light", "Medium", "Heavy"]
    gsm_estimate: int | None = Field(description="rough grams per square metre, null if unsure")
    quality_grade: Literal["A", "B", "C"]
    quality_note: str = Field(description="max 6 words, e.g. 'Clean, usable'")
    tags: list[str]
    good_for: list[str]
    best_buyers: list[str]
    price_per_kg_inr: float
    price_low_inr: float
    price_high_inr: float


def describe(db: Session, *, photo_url: str, weight_kg: Decimal, fibre: str, colour: str | None) -> ListingDraft:
    if not settings.openai_api_key:
        return _fallback(db, weight_kg=weight_kg, fibre=fibre, colour=colour, notice=NOTICE_NO_KEY)

    reference = suggest_price(db, fibre, "B").expected_paise
    seller_text = (
        f"Seller's details: fibre = {fibre}; colour = {colour or 'not given'}; "
        f"lot weight = {_kg(weight_kg)} kg. Grade-B reference price for this fibre: "
        f"Rs {paise_to_rupees(reference):.0f} per kg."
    )
    try:
        ai = _call_openai(read_photo(photo_url), seller_text)
    except Exception as exc:  # timeout, network, auth, schema-invalid output: all mean "use the fallback"
        log.warning("AI describe failed, using fallback: %s: %s", type(exc).__name__, exc)
        ai = None
    if ai is None:
        return _fallback(db, weight_kg=weight_kg, fibre=fibre, colour=colour, notice=NOTICE_FAILED)

    price = suggest_price(db, fibre, ai.quality_grade, ai.price_per_kg_inr, ai.price_low_inr, ai.price_high_inr)
    gsm = ai.gsm_estimate if ai.gsm_estimate and 10 <= ai.gsm_estimate <= 2000 else None
    return ListingDraft(
        title=_clip(ai.title, 160) or _fallback_title(fibre, colour),
        description=_clip(ai.description, 4000) or _fallback_description(fibre, colour, weight_kg),
        fibre=fibre.strip(),
        weave=_clip(ai.weave, 60) or None,
        colour=(colour or "").strip() or _clip(ai.colour, 60) or None,
        weight_kg=float(weight_kg),
        weight_class=ai.weight_class,
        gsm=gsm,
        quality_grade=ai.quality_grade,
        quality_note=_clip(ai.quality_note, 120) or "",
        tags=_tidy(ai.tags, 6),
        good_for=_tidy(ai.good_for, 4),
        best_buyers=_tidy(ai.best_buyers, 3),
        price_per_kg=paise_to_rupees(price.price_paise),
        price_range=[paise_to_rupees(price.low_paise), paise_to_rupees(price.high_paise)],
        source="ai",
        notice=NOTICE_PRICE if price.adjusted else None,
        price_adjusted=price.adjusted,
    )


def _call_openai(image_jpeg: bytes, seller_text: str) -> AIListingDraft | None:
    """One structured-output call. Returns None on a refusal. Kept separate so tests can replace it."""
    client = OpenAI(api_key=settings.openai_api_key, timeout=settings.ai_timeout_seconds, max_retries=1)
    image_url = "data:image/jpeg;base64," + base64.b64encode(image_jpeg).decode()
    response = client.responses.parse(
        model=settings.openai_model,
        instructions=INSTRUCTIONS,
        input=[
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": seller_text},
                    {"type": "input_image", "image_url": image_url, "detail": "auto"},
                ],
            }
        ],
        text_format=AIListingDraft,
        max_output_tokens=2000,
    )
    return response.output_parsed


# ---------------------------------------------------------------- rule-based draft

def _fallback(db: Session, *, weight_kg: Decimal, fibre: str, colour: str | None, notice: str) -> ListingDraft:
    """A plain, honest draft built only from what the seller typed plus the fibre profile.
    Grade defaults to B ("not checked") because nobody has looked at the photo."""
    profile = profile_for(fibre)
    price = suggest_price(db, fibre, "B")
    colour = (colour or "").strip() or None
    return ListingDraft(
        title=_fallback_title(fibre, colour),
        description=_fallback_description(fibre, colour, weight_kg),
        fibre=fibre.strip(),
        weave=None,
        colour=colour,
        weight_kg=float(weight_kg),
        weight_class=profile.weight_class,
        gsm=None,
        quality_grade="B",
        quality_note="Not graded yet, please check",
        tags=_tidy([fibre, colour or "", profile.weight_class], 6),
        good_for=list(profile.good_for),
        best_buyers=list(profile.best_buyers),
        price_per_kg=paise_to_rupees(price.price_paise),
        price_range=[paise_to_rupees(price.low_paise), paise_to_rupees(price.high_paise)],
        source="fallback",
        notice=notice,
    )


def _fallback_title(fibre: str, colour: str | None) -> str:
    return f"{colour or ''} {fibre.strip().lower()} off-cuts".strip().capitalize()


def _fallback_description(fibre: str, colour: str | None, weight_kg: Decimal) -> str:
    good_for = profile_for(fibre).good_for
    shade = (colour or "Mixed-colour").strip()
    return (
        f"{shade} {fibre.strip().lower()} off-cuts, {_kg(weight_kg)} kg in this lot. "
        f"Suitable for {good_for[0]} and {good_for[1]}."
    )


# ---------------------------------------------------------------- tidy helpers

def _kg(weight_kg: Decimal) -> str:
    return f"{Decimal(weight_kg).normalize():f}"  # 12.50 -> "12.5"


def _clip(text: str | None, limit: int) -> str:
    return (text or "").strip()[:limit]


def _tidy(values: list[str], limit: int) -> list[str]:
    """Lower-case, trimmed, de-duplicated, at most `limit` items."""
    out: list[str] = []
    for v in values:
        item = (v or "").strip().lower()[:40]
        if item and item not in out:
            out.append(item)
    return out[:limit]
