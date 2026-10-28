"""Matched for you: which live lots suit a buyer, and why.

    score = 0.60 x (share of the buyer's interests found in the lot's tags/fibre)
          + 0.25 x (the buyer's business type is one of the lot's best buyers)
          + 0.15 x (buyer and unit are in the same state; cheaper, faster pickup)

Every match carries its reasons ("cotton", "bag makers", "same state") so the UI
can say why, and the viva can explain the formula. Buyers rate matches 👍/👎
(match_feedback), which gives "% of matches rated useful".

When a lot goes live, buyers scoring >= NOTIFY_THRESHOLD get a notification.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Listing, ListingStatus, MatchFeedback, User, UserRole
from app.services.notifications import notify

W_TAGS, W_TYPE, W_STATE = 0.60, 0.25, 0.15
NOTIFY_THRESHOLD = 0.40  # e.g. a quarter of your interests + your business type


def _singular(text: str) -> str:
    """'Bag makers' -> 'bag maker', 'Artisans' -> 'artisan' (good enough for matching labels)."""
    words = []
    for w in text.lower().replace("/", " ").split():
        words.append(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w)
    return " ".join(words)


def _business_match(business_type: str | None, best_buyers: list[str]) -> str | None:
    if not business_type:
        return None
    mine = _singular(business_type)
    for label in best_buyers or []:
        theirs = _singular(label)
        if theirs and (theirs in mine or mine in theirs):
            return label
    return None


def score(listing: Listing, buyer: User) -> tuple[float, list[str]]:
    interests = {i.strip().lower() for i in (buyer.interests or []) if i.strip()}
    terms = {t.lower() for t in (listing.tags or [])} | {listing.fibre.lower()}
    hits = sorted(interests & terms)
    type_hit = _business_match(buyer.business_type, listing.best_buyers)
    seller_state = listing.seller.state if listing.seller else None
    same_state = bool(buyer.state and seller_state and buyer.state.strip().lower() == seller_state.strip().lower())

    value = (W_TAGS * (len(hits) / len(interests)) if interests else 0) + (W_TYPE if type_hit else 0) + (
        W_STATE if same_state else 0)
    reasons = hits + ([type_hit] if type_hit else []) + (["same state"] if same_state else [])
    return round(value, 3), reasons


def matched_listings(db: Session, buyer: User, limit: int) -> tuple[list[tuple[Listing, float, list[str]]], bool]:
    """(results, fallback). Fallback = nothing matched, so show the newest live lots instead."""
    live = db.scalars(
        select(Listing).options(selectinload(Listing.seller), selectinload(Listing.photos))
        .where(Listing.status == ListingStatus.live)
        .order_by(Listing.created_at.desc(), Listing.id.desc())
    ).all()
    scored = [(l, *score(l, buyer)) for l in live]
    matches = [m for m in scored if m[1] > 0]
    if not matches:
        return [(l, 0.0, []) for l in live[:limit]], True
    # stable sort keeps newest-first among equal scores
    matches.sort(key=lambda m: m[1], reverse=True)
    return matches[:limit], False


def notify_matching_buyers(db: Session, listing: Listing) -> int:
    """Called when a lot goes live. Returns how many buyers were told (caller commits)."""
    told = 0
    for buyer in db.scalars(select(User).where(User.role == UserRole.buyer)):
        value, reasons = score(listing, buyer)
        if value >= NOTIFY_THRESHOLD:
            notify(db, buyer.id, "match", "✨", f"New lot matches you: {listing.title}",
                   f"{listing.code} · {', '.join(reasons[:3])}", "ok")
            told += 1
    return told


def match_accuracy(db: Session, buyer: User) -> tuple[int | None, int]:
    """(% of this buyer's rated matches marked useful, how many were rated)."""
    total = db.scalar(select(func.count()).select_from(MatchFeedback).where(MatchFeedback.user_id == buyer.id))
    if not total:
        return None, 0
    useful = db.scalar(select(func.count()).select_from(MatchFeedback).where(
        MatchFeedback.user_id == buyer.id, MatchFeedback.useful.is_(True)))
    return round(100 * useful / total), total
