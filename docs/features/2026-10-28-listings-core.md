# Feature: Listings core (Phase 1)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
Sellers can upload a fabric photo, publish a lot, edit it and withdraw it. Buyers can browse live lots with filters, sort, search and pagination, open a lot, and save it. This unblocks the web Post scrap / Browse / My listings / Saved screens (Phases 7–8) and the Flutter app (Phase 11).

## Approach
- **Photos:** `services/storage.py` is the only place that knows where files live.
  - Validate the type (header and real format via Pillow) and size (≤ 5 MB).
  - Fix phone rotation (EXIF), resize to ≤ 1024 px, write a 400 px thumbnail.
  - Compute the dominant colour so the UI swatch still works.
  - Moving to Cloudinary later changes only this file.
- **Listings API:** owner-only edit and withdraw, and only while the lot is `draft`/`live` (409 once reserved or sold). Withdraw is a soft delete (`withdrawn`) so order history stays intact.
- **Browse:** `live` lots only. Filters for fibre, weight class and grade; `q` matches each word against title, description, fibre, colour, weave and tags. Sort by newest, price per kg ↑↓ or heaviest. 12 per page by default.
- **Response shape:** matches `flow/src/data/listings.js` (`pricePerKg`, `priceRange`, `swatch`, `factory{…}`, `postedOn`), plus `code` (`L-1041`), `photoUrl`, `thumbUrl`, `isSaved`, `isMine`.
- **No schema change:** every table already exists from PR #1.

## Changes
| File | What changed |
|---|---|
| `backend/app/services/storage.py` | new: photo validation, resize, thumbnail, dominant colour, URL helpers |
| `backend/app/routers/uploads.py` | new: `POST /api/uploads/photo` (seller) |
| `backend/app/schemas/listing.py` | new: `ListingIn`, `ListingUpdate`, `ListingOut`, `ListingPage`, `SaveOut` |
| `backend/app/routers/listings.py` | new: browse, mine, detail, create, edit, withdraw, save/unsave, saved |
| `backend/app/main.py` | mount the two new routers |
| `backend/tests/test_uploads.py`, `test_listings.py` | new tests |

## Test checklist
- [x] Upload: a valid PNG returns a photo, a thumbnail and a swatch; a wrong type → 415; over 5 MB → 413; a buyer → 403
- [x] Create: seller OK; buyer → 403; a photo URL we didn't issue → 422
- [x] Browse: each filter, each sort, `q` search, pagination totals; non-live lots hidden
- [x] Detail: a non-owner view adds 1; draft/withdrawn hidden from others (404)
- [x] Edit/withdraw: non-owner → 403; a sold lot → 409; withdraw is idempotent
- [x] Save: saving twice keeps `saves` at +1; unsave decrements; `GET /saved` lists them

## Proof
- `pytest`: **38 passed** (22 new: 5 upload, 17 listings), 7 s.
- Live HTTP run on a fresh SQLite DB:
  - seller uploads a 2400×1800 JPEG → 1024 px main + 400 px thumb + swatch `#D4A62C`
  - `GET /uploads/…jpg` → 200 image/jpeg
  - publish → `L-1042` live, ₹3,080 total
  - buyer search "mustard drill" finds it
  - save → `saves: 1`, listed in `/saved`
  - buyer PATCH → 403
- Not yet checked on real MySQL (none on this machine). The queries use only portable SQL (`LOWER … LIKE … ESCAPE '/'`, `CAST(json AS CHAR)`); verify in Phase 12.

## Rollback
Revert this PR. There's no migration; uploaded files in `uploads/` can simply be deleted.

## Follow-ups
- Phase 2 adds `aiRaw` on create to compute `ai_kept`.
- Phase 3 releases expired reservations, so `reserved` lots come back to browse.
- Phase 12 adds a Cloudinary backend to `storage.py` for production.
