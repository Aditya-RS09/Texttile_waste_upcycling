"""Price suggestions for a scrap lot: the AI suggests, these rules decide.

    expected price = reference price for the fibre (per kg, grade B)
                     x grade multiplier (A 1.15, B 1.00, C 0.70)

    AI price outside [0.5 x, 1.75 x] the expected price -> clamped to the nearest edge
    final price and range are rounded to the nearest Rs 5

Why: a vision model can misread a photo and suggest Rs 5,000/kg for cotton
scrap. Clamping keeps every suggestion explainable in the viva ("reference
price x grade, within a band") while still letting the AI move the price.

Reference prices come from the `reference_prices` table when a row exists
(editable without a deploy), otherwise from DEFAULT_PROFILES below.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ReferencePrice
from app.services.money import rupees_to_paise

GRADE_MULTIPLIER = {"A": Decimal("1.15"), "B": Decimal("1.00"), "C": Decimal("0.70")}
CLAMP_LOW = Decimal("0.5")
CLAMP_HIGH = Decimal("1.75")
RANGE_SPREAD = Decimal("0.08")  # suggested range = price +/- 8%
STEP_PAISE = 500                # Rs 5


@dataclass(frozen=True)
class FibreProfile:
    name: str               # display name, also the reference_prices key
    base_price_rupees: int  # grade-B scrap price per kg
    weight_class: str       # typical fabric weight (Light / Medium / Heavy)
    good_for: tuple[str, ...]
    best_buyers: tuple[str, ...]


# Base prices follow the Review-1 demo lots (flow/src/data/listings.js).
# They are PLACEHOLDERS until a cited market source replaces them
# (see docs/PRD.md open questions). Keys are lower-case for matching.
DEFAULT_PROFILES: dict[str, FibreProfile] = {
    p.name.lower(): p
    for p in (
        FibreProfile("Cotton", 195, "Medium", ("tote bags", "pouches", "quilting", "patchwork"),
                     ("bag makers", "quilters", "artisans")),
        FibreProfile("Cotton jersey", 160, "Light", ("soft toys", "baby items", "rag rugs", "cleaning cloths"),
                     ("toy makers", "craft studios")),
        FibreProfile("Denim", 240, "Heavy", ("bag straps", "patchwork", "aprons", "coasters"),
                     ("bag makers", "upcycle brands")),
        FibreProfile("Poly-cotton", 95, "Light", ("bag lining", "pouches", "practice fabric", "stuffing"),
                     ("bag makers", "students", "tailoring schools")),
        FibreProfile("Linen", 410, "Medium", ("cushion covers", "table runners", "clothing", "wall hangings"),
                     ("home decor brands", "slow fashion labels")),
        FibreProfile("Silk blend", 620, "Light", ("jewellery", "clutch bags", "festive decor", "trims"),
                     ("artisans", "jewellery makers", "decor brands")),
        FibreProfile("Nylon", 230, "Light", ("pouches", "rain covers", "gear bags", "kites"),
                     ("outdoor brands", "bag makers")),
        FibreProfile("Polyester", 150, "Medium", ("soft toys", "pet beds", "blankets", "stuffing"),
                     ("toy makers", "pet product brands")),
    )
}
OTHER_PROFILE = FibreProfile("Other", 150, "Medium", ("patchwork", "pouches", "craft projects"),
                             ("artisans", "students"))


def profile_for(fibre: str) -> FibreProfile:
    """Exact match first, then the longest known fibre name contained in the
    input ("Cotton canvas" -> Cotton, "Cotton jersey knit" -> Cotton jersey)."""
    key = fibre.strip().lower()
    if key in DEFAULT_PROFILES:
        return DEFAULT_PROFILES[key]
    contained = [name for name in DEFAULT_PROFILES if name in key]
    if contained:
        return DEFAULT_PROFILES[max(contained, key=len)]
    return OTHER_PROFILE


def reference_row(db: Session, fibre: str) -> ReferencePrice | None:
    """The reference_prices row for this fibre's profile (also used for CO2 / new-fabric price)."""
    name = profile_for(fibre).name.lower()
    return db.scalar(select(ReferencePrice).where(func.lower(ReferencePrice.fibre) == name))


def reference_price_paise(db: Session, fibre: str) -> int:
    """Grade-B price per kg. A reference_prices row (if any) beats the default."""
    profile = profile_for(fibre)
    row = reference_row(db, fibre)
    if row is not None and row.base_scrap_price_per_kg_paise > 0:
        return row.base_scrap_price_per_kg_paise
    return profile.base_price_rupees * 100


def _round_step(paise: Decimal) -> int:
    steps = (paise / STEP_PAISE).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return max(STEP_PAISE, int(steps) * STEP_PAISE)


@dataclass(frozen=True)
class PriceSuggestion:
    price_paise: int
    low_paise: int
    high_paise: int
    expected_paise: int  # reference x grade, before the AI moved it
    adjusted: bool       # True when the AI's price was outside the allowed band


def suggest_price(
    db: Session,
    fibre: str,
    grade: str,
    ai_price_rupees: float | None = None,
    ai_low_rupees: float | None = None,
    ai_high_rupees: float | None = None,
) -> PriceSuggestion:
    expected = Decimal(reference_price_paise(db, fibre)) * GRADE_MULTIPLIER.get(grade, Decimal("1"))
    floor, ceiling = expected * CLAMP_LOW, expected * CLAMP_HIGH

    if ai_price_rupees is None or ai_price_rupees <= 0:
        price, adjusted = expected, False
    else:
        asked = Decimal(rupees_to_paise(ai_price_rupees))
        price = min(max(asked, floor), ceiling)
        adjusted = price != asked
    price_paise = _round_step(price)

    # keep the AI's range only if it is sane: inside the band and around the final price
    low, high = None, None
    if ai_low_rupees and ai_high_rupees and not adjusted:
        low, high = _round_step(Decimal(rupees_to_paise(ai_low_rupees))), _round_step(Decimal(rupees_to_paise(ai_high_rupees)))
        if not (floor <= low <= price_paise <= high <= ceiling):
            low, high = None, None
    if low is None:
        low = _round_step(price_paise * (1 - RANGE_SPREAD))
        high = _round_step(price_paise * (1 + RANGE_SPREAD))

    return PriceSuggestion(price_paise, low, high, _round_step(expected), adjusted)
