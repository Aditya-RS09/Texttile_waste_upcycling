"""Listings: browse, detail, create, edit, withdraw, and buyer saves (♡).

Used by the web pages Browse / Listing detail / Post scrap / My listings /
Saved lots (Phases 7-8) and by the Flutter app (Phase 11).

Visibility rules:
- browse shows `live` lots only
- detail also shows `reserved` and `sold` lots (buyers open them from their orders);
  `draft` and `withdrawn` are visible only to the owner (and admins)
- only the owner can edit or withdraw, and only while the lot is `draft` or `live`
"""

import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import String, cast, delete, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_user, require_role
from app.db.session import get_db
from app.models import (
    Listing,
    ListingPhoto,
    ListingStatus,
    QualityGrade,
    MatchFeedback,
    SavedListing,
    User,
    UserRole,
    WeightClass,
)
from app.schemas.listing import (
    FactoryOut,
    ListingIn,
    ListingOut,
    ListingPage,
    ListingUpdate,
    MatchedListingOut,
    MatchedPage,
    MatchFeedbackIn,
    MatchFeedbackOut,
    SaveOut,
    SortOption,
)
from app.services.draft_tokens import kept_unedited, read_draft
from app.services.money import order_amounts, paise_to_rupees, rupees_to_paise
from app.services import matching
from app.services.orders import release_expired_reservations
from app.services.storage import is_our_photo, thumb_url_for

router = APIRouter(tags=["listings"])

PUBLIC_STATUSES = (ListingStatus.live, ListingStatus.reserved, ListingStatus.sold)
EDITABLE_STATUSES = (ListingStatus.draft, ListingStatus.live)

# ties broken by id so pagination never repeats or skips a lot
ORDER_BY = {
    "newest": (Listing.created_at.desc(), Listing.id.desc()),
    "price_asc": (Listing.price_per_kg_paise.asc(), Listing.id.desc()),
    "price_desc": (Listing.price_per_kg_paise.desc(), Listing.id.desc()),
    "heaviest": (Listing.weight_kg.desc(), Listing.id.desc()),
}

# text columns that `q` searches; tags are a JSON list, cast to text so one LIKE covers them
SEARCH_COLUMNS = (
    Listing.title,
    Listing.description,
    Listing.fibre,
    Listing.colour,
    Listing.weave,
    cast(Listing.tags, String),
)

PHOTO_NOT_OURS = "Upload the photo with /api/uploads/photo first, then send the photoUrl it returned."


# ---------------------------------------------------------------- helpers

def _like(word: str) -> str:
    # escape LIKE wildcards typed by the user; "/" is a safe escape char on MySQL and SQLite
    word = word.replace("/", "//").replace("%", "/%").replace("_", "/_")
    return f"%{word}%"


def _match_words(stmt, q: str):
    """Every word must appear somewhere ("blue cotton" = blue AND cotton)."""
    for word in q.lower().split()[:6]:
        pattern = _like(word)
        stmt = stmt.where(or_(*(func.lower(c).like(pattern, escape="/") for c in SEARCH_COLUMNS)))
    return stmt


def _load(db: Session, listing_id: int, *, lock: bool = False) -> Listing:
    stmt = (
        select(Listing)
        .options(selectinload(Listing.seller), selectinload(Listing.photos))
        .where(Listing.id == listing_id)
    )
    listing = db.scalar(stmt.with_for_update() if lock else stmt)
    if listing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found.")
    return listing


def _owned(db: Session, listing_id: int, user: User, *, lock: bool = False) -> Listing:
    listing = _load(db, listing_id, lock=lock)
    if listing.seller_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only change your own lots.")
    return listing


def _saved_ids(db: Session, user: User, listing_ids: list[int]) -> set[int]:
    if user.role is not UserRole.buyer or not listing_ids:
        return set()
    rows = db.scalars(
        select(SavedListing.listing_id).where(
            SavedListing.user_id == user.id, SavedListing.listing_id.in_(listing_ids)
        )
    )
    return set(rows)


def to_listing_out(listing: Listing, viewer: User, saved_ids: set[int] = frozenset()) -> ListingOut:
    """Model -> the camelCase shape the frontend's ListingCard expects. Also used by
    other routers (orders, dashboards) that embed a lot."""
    primary = next((p for p in listing.photos if p.is_primary), None) or (
        listing.photos[0] if listing.photos else None
    )
    amount_paise, _fee, _payout = order_amounts(listing.weight_kg, listing.price_per_kg_paise, 0)
    has_range = listing.price_min_paise is not None and listing.price_max_paise is not None
    seller = listing.seller
    return ListingOut(
        id=listing.id,
        code=listing.code,
        title=listing.title,
        description=listing.description,
        fibre=listing.fibre,
        weave=listing.weave,
        colour=listing.colour,
        swatch=listing.swatch_hex,
        weight_kg=float(listing.weight_kg),
        weight_class=listing.weight_class,
        gsm=listing.gsm,
        quality_grade=listing.quality_grade,
        quality_note=listing.quality_note,
        price_per_kg=paise_to_rupees(listing.price_per_kg_paise),
        price_range=[paise_to_rupees(listing.price_min_paise), paise_to_rupees(listing.price_max_paise)]
        if has_range
        else None,
        total_price=paise_to_rupees(amount_paise),
        tags=listing.tags or [],
        good_for=listing.good_for or [],
        best_buyers=listing.best_buyers or [],
        status=listing.status,
        views=listing.views,
        saves=listing.saves,
        ai_kept=listing.ai_kept,
        photo_url=primary.url if primary else None,
        thumb_url=thumb_url_for(primary.url) if primary else None,
        factory=FactoryOut(
            id=seller.id, name=seller.name, city=seller.city, state=seller.state, verified=seller.verified
        ),
        posted_on=listing.created_at.date().isoformat(),
        is_saved=listing.id in saved_ids,
        is_mine=listing.seller_id == viewer.id,
    )


def _page(db: Session, stmt, order, page: int, page_size: int, viewer: User) -> ListingPage:
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    items = db.scalars(
        stmt.options(selectinload(Listing.seller), selectinload(Listing.photos))
        .order_by(*order)
        .limit(page_size)
        .offset((page - 1) * page_size)
    ).all()
    saved = _saved_ids(db, viewer, [l.id for l in items])
    return ListingPage(
        items=[to_listing_out(l, viewer, saved) for l in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


# ---------------------------------------------------------------- browse

@router.get("/listings", response_model=ListingPage)
def browse(
    fibre: str | None = Query(None, max_length=60, description="exact fibre, e.g. Cotton"),
    weight_class: WeightClass | None = Query(None, alias="weightClass"),
    grade: QualityGrade | None = None,
    q: str | None = Query(None, max_length=100, description="words matched in title, description, fibre, colour, weave, tags"),
    sort: SortOption = "newest",
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=48, alias="pageSize"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ListingPage:
    release_expired_reservations(db)  # holds that ran out go back on sale before we read
    stmt = select(Listing).where(Listing.status == ListingStatus.live)
    if fibre:
        stmt = stmt.where(func.lower(Listing.fibre) == fibre.strip().lower())
    if weight_class:
        stmt = stmt.where(Listing.weight_class == weight_class)
    if grade:
        stmt = stmt.where(Listing.quality_grade == grade)
    if q:
        stmt = _match_words(stmt, q)
    return _page(db, stmt, ORDER_BY[sort], page, page_size, user)


@router.get("/listings/mine", response_model=ListingPage)
def my_listings(
    status_filter: ListingStatus | None = Query(None, alias="status"),
    q: str | None = Query(None, max_length=100, description="same word search as browse (the seller's top-bar search)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=48, alias="pageSize"),
    seller: User = Depends(require_role(UserRole.seller)),
    db: Session = Depends(get_db),
) -> ListingPage:
    release_expired_reservations(db)
    stmt = select(Listing).where(Listing.seller_id == seller.id)
    if status_filter:
        stmt = stmt.where(Listing.status == status_filter)
    if q:
        stmt = _match_words(stmt, q)
    return _page(db, stmt, ORDER_BY["newest"], page, page_size, seller)


@router.get("/saved", response_model=ListingPage)
def saved_listings(
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=48, alias="pageSize"),
    buyer: User = Depends(require_role(UserRole.buyer)),
    db: Session = Depends(get_db),
) -> ListingPage:
    # any status: a saved lot that sold should still show up, marked sold
    stmt = select(Listing).join(SavedListing, SavedListing.listing_id == Listing.id).where(
        SavedListing.user_id == buyer.id
    )
    return _page(db, stmt, (SavedListing.created_at.desc(), Listing.id.desc()), page, page_size, buyer)


@router.get("/listings/matched", response_model=MatchedPage)
def matched_for_me(
    limit: int = Query(12, ge=1, le=48),
    buyer: User = Depends(require_role(UserRole.buyer)),
    db: Session = Depends(get_db),
) -> MatchedPage:
    """'Matched for you' on the buyer dashboard. Scoring + reasons: services/matching.py."""
    release_expired_reservations(db)
    results, fallback = matching.matched_listings(db, buyer, limit)
    ids = [l.id for l, _, _ in results]
    saved = _saved_ids(db, buyer, ids)
    feedback = dict(db.execute(select(MatchFeedback.listing_id, MatchFeedback.useful).where(
        MatchFeedback.user_id == buyer.id, MatchFeedback.listing_id.in_(ids))).all()) if ids else {}
    items = [
        MatchedListingOut(**to_listing_out(l, buyer, saved).model_dump(), match_score=s, match_reasons=r,
                          my_feedback=feedback.get(l.id))
        for l, s, r in results
    ]
    return MatchedPage(items=items, based_on=buyer.interests or [], fallback=fallback)


@router.post("/listings/{listing_id}/match-feedback", response_model=MatchFeedbackOut)
def rate_match(
    listing_id: int,
    body: MatchFeedbackIn,
    buyer: User = Depends(require_role(UserRole.buyer)),
    db: Session = Depends(get_db),
) -> MatchFeedbackOut:
    """👍 / 👎 on a matched lot; changing your mind overwrites the earlier answer."""
    _load(db, listing_id)  # 404 for unknown lots
    row = db.get(MatchFeedback, (buyer.id, listing_id))
    if row is None:
        db.add(MatchFeedback(user_id=buyer.id, listing_id=listing_id, useful=body.useful))
    else:
        row.useful = body.useful
    db.commit()
    return MatchFeedbackOut(useful=body.useful, match_accuracy=matching.match_accuracy(db, buyer)[0])


# ---------------------------------------------------------------- one lot

@router.get("/listings/{listing_id}", response_model=ListingOut)
def listing_detail(
    listing_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ListingOut:
    release_expired_reservations(db)
    listing = _load(db, listing_id)
    is_owner = listing.seller_id == user.id
    if listing.status not in PUBLIC_STATUSES and not is_owner and user.role is not UserRole.admin:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found.")

    if not is_owner:
        # count in SQL so two simultaneous views both count; keep updated_at untouched
        db.execute(
            update(Listing)
            .where(Listing.id == listing_id)
            .values(views=Listing.views + 1, updated_at=Listing.updated_at)
        )
        db.commit()
        db.refresh(listing)
    return to_listing_out(listing, user, _saved_ids(db, user, [listing.id]))


@router.post("/listings", response_model=ListingOut, status_code=status.HTTP_201_CREATED)
def create_listing(
    body: ListingIn,
    seller: User = Depends(require_role(UserRole.seller)),
    db: Session = Depends(get_db),
) -> ListingOut:
    if not is_our_photo(body.photo_url):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, PHOTO_NOT_OURS)

    low, high = body.price_range if body.price_range else (None, None)

    # "AI descriptions kept without editing" (PPT target 85%): compare against the
    # server-signed draft. No token, or a forged/expired/other seller's one -> not counted.
    ai_raw, ai_kept = None, None
    if body.ai_draft_token:
        draft = read_draft(body.ai_draft_token, seller.id)
        if draft is not None:
            ai_raw, ai_kept = draft, kept_unedited(draft, body.title, body.description)

    listing = Listing(
        seller_id=seller.id,
        title=body.title.strip(),
        description=body.description.strip(),
        fibre=body.fibre.strip(),
        weave=body.weave,
        colour=body.colour,
        swatch_hex=body.swatch,
        weight_kg=body.weight_kg,
        weight_class=body.weight_class,
        gsm=body.gsm,
        quality_grade=body.quality_grade,
        quality_note=body.quality_note,
        price_per_kg_paise=rupees_to_paise(body.price_per_kg),
        price_min_paise=rupees_to_paise(low) if low is not None else None,
        price_max_paise=rupees_to_paise(high) if high is not None else None,
        tags=body.tags or [],
        good_for=body.good_for or [],
        best_buyers=body.best_buyers or [],
        status=ListingStatus(body.status),
        ai_raw=ai_raw,
        ai_kept=ai_kept,
    )
    listing.photos.append(ListingPhoto(url=body.photo_url, is_primary=True))
    db.add(listing)
    db.commit()
    listing = _load(db, listing.id)
    if listing.status is ListingStatus.live:
        matching.notify_matching_buyers(db, listing)
        db.commit()
    return to_listing_out(listing, seller)


# columns that can't be blanked out with an explicit null in a PATCH
_REQUIRED_ON_UPDATE = {"title", "description", "fibre", "weight_kg", "price_per_kg", "photo_url", "status"}
# request field -> model column, for fields that map 1:1
_DIRECT = {
    "weave": "weave",
    "colour": "colour",
    "swatch": "swatch_hex",
    "weight_kg": "weight_kg",
    "weight_class": "weight_class",
    "gsm": "gsm",
    "quality_grade": "quality_grade",
    "quality_note": "quality_note",
    "tags": "tags",
    "good_for": "good_for",
    "best_buyers": "best_buyers",
}


@router.patch("/listings/{listing_id}", response_model=ListingOut)
def update_listing(
    listing_id: int,
    body: ListingUpdate,
    seller: User = Depends(require_role(UserRole.seller)),
    db: Session = Depends(get_db),
) -> ListingOut:
    # A buyer may be reserving the lot while its owner is saving a replacement.
    listing = _owned(db, listing_id, seller, lock=True)
    if listing.status not in EDITABLE_STATUSES:
        raise HTTPException(status.HTTP_409_CONFLICT, f"This lot is {listing.status.value} and can't be edited.")

    changes = body.model_dump(exclude_unset=True)
    blanked = sorted(k for k in _REQUIRED_ON_UPDATE & changes.keys() if changes[k] is None)
    if blanked:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"These fields can't be empty: {', '.join(blanked)}.")

    for field, column in _DIRECT.items():
        if field in changes:
            value = changes[field]
            setattr(listing, column, [] if value is None and field in ("tags", "good_for", "best_buyers") else value)
    for field in ("title", "description", "fibre"):
        if field in changes:
            setattr(listing, field, changes[field].strip())
    if "price_per_kg" in changes:
        listing.price_per_kg_paise = rupees_to_paise(changes["price_per_kg"])
    if "price_range" in changes:
        rng = changes["price_range"]
        listing.price_min_paise = rupees_to_paise(rng[0]) if rng else None
        listing.price_max_paise = rupees_to_paise(rng[1]) if rng else None
    went_live = changes.get("status") == "live" and listing.status is ListingStatus.draft
    if "status" in changes:
        listing.status = ListingStatus(changes["status"])
    if "photo_url" in changes:
        url = changes["photo_url"]
        if not is_our_photo(url):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, PHOTO_NOT_OURS)
        # Read the latest photos under the same lock, including on MySQL's repeatable reads.
        photos = db.scalars(select(ListingPhoto).where(ListingPhoto.listing_id == listing_id)
                            .order_by(ListingPhoto.id).with_for_update()).all()
        primary = next((photo for photo in photos if photo.url == url), None)
        for photo in photos:
            photo.is_primary = photo is primary
        if primary is None:
            db.add(ListingPhoto(listing_id=listing_id, url=url, is_primary=True))

    db.commit()
    db.expire(listing, ["photos"])
    listing = _load(db, listing.id)
    if went_live:
        matching.notify_matching_buyers(db, listing)
        db.commit()
    return to_listing_out(listing, seller)


@router.delete("/listings/{listing_id}", response_model=ListingOut)
def withdraw_listing(
    listing_id: int,
    seller: User = Depends(require_role(UserRole.seller)),
    db: Session = Depends(get_db),
) -> ListingOut:
    """Soft delete: the lot leaves the market but stays in the seller's history."""
    listing = _owned(db, listing_id, seller)
    if listing.status is not ListingStatus.withdrawn:
        if listing.status not in EDITABLE_STATUSES:
            raise HTTPException(
                status.HTTP_409_CONFLICT, f"This lot is {listing.status.value} and can't be withdrawn."
            )
        listing.status = ListingStatus.withdrawn
        db.commit()
    return to_listing_out(listing, seller)


# ---------------------------------------------------------------- saves (♡)

@router.post("/listings/{listing_id}/save", response_model=SaveOut)
def save_listing(
    listing_id: int,
    buyer: User = Depends(require_role(UserRole.buyer)),
    db: Session = Depends(get_db),
) -> SaveOut:
    listing = _load(db, listing_id)
    if listing.status not in PUBLIC_STATUSES:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found.")

    if db.get(SavedListing, (buyer.id, listing_id)) is None:
        try:
            db.add(SavedListing(user_id=buyer.id, listing_id=listing_id))
            db.execute(update(Listing).where(Listing.id == listing_id).values(
                saves=Listing.saves + 1, updated_at=Listing.updated_at))
            db.commit()
        except IntegrityError:
            db.rollback()  # a double-click saved it a moment ago; that's fine
    db.refresh(listing)
    return SaveOut(saved=True, saves=listing.saves)


@router.delete("/listings/{listing_id}/save", response_model=SaveOut)
def unsave_listing(
    listing_id: int,
    buyer: User = Depends(require_role(UserRole.buyer)),
    db: Session = Depends(get_db),
) -> SaveOut:
    listing = _load(db, listing_id)
    removed = db.execute(
        delete(SavedListing).where(SavedListing.user_id == buyer.id, SavedListing.listing_id == listing_id)
    ).rowcount
    if removed:
        db.execute(update(Listing).where(Listing.id == listing_id, Listing.saves > 0).values(
            saves=Listing.saves - 1, updated_at=Listing.updated_at))
    db.commit()
    db.refresh(listing)
    return SaveOut(saved=False, saves=listing.saves)
