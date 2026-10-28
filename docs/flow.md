# Flow

_Last updated: 2026-10-28 · claude-opus-5-5_

How execution moves between files and functions on the main paths. Only paths that exist today are listed; each phase adds its own.

## User logs in (API side, live since PR #1)
1. `backend/app/routers/auth.py` → `login()` receives `LoginIn` (`schemas/auth.py`, camelCase aliases).
2. It looks the user up by lower-cased email and checks the password with `core/security.py` → `verify_password()` (bcrypt).
3. `_token_response()` → `create_access_token()` signs a JWT (`sub` = user id, 7-day expiry) and returns `{token, user: UserOut}`.

Failure handling: an unknown email and a wrong password both return 401 "Wrong email or password." (no account discovery). Validation errors return 422.

## Any protected request (API side)
1. `core/deps.py` → `get_current_user()`: `HTTPBearer` reads the header → `decode_access_token()` → loads the `User` from the DB.
2. `require_role(...)` checks the **DB** role, not the token claim.

Failure handling: no/invalid/expired token → 401 with `WWW-Authenticate: Bearer`; wrong role → 403.

## Seller posts a lot (API side, Phase 1)
1. `routers/uploads.py` → `upload_photo()` reads at most 5 MB + 1 byte, then calls `services/storage.py` → `save_photo()`. That validates the header and the decoded format, fixes EXIF rotation, writes a 1024 px JPEG + a 400 px thumbnail, and computes the dominant-colour swatch. It returns `{photoUrl, thumbUrl, swatch}`.
2. _(Phase 2 inserts `/ai/describe` here.)_
3. `routers/listings.py` → `create_listing()` checks `is_our_photo()`, converts ₹ to paise (`services/money.py`), stores the lot + primary `ListingPhoto`, and returns `to_listing_out()` (camelCase, `ListingCard` shape).

Failure handling: a bad file → 413/415 with a readable `detail`; a photo URL we didn't issue → 422; a non-seller → 403.

## Buyer browses (API side, Phase 1)
1. `routers/listings.py` → `browse()` builds one SELECT: `live` only + optional fibre / weightClass / grade filters + one `LIKE` group per search word across title, description, fibre, colour, weave and tags.
2. `_page()` counts, applies the sort (`ORDER_BY`, ties broken by id), eager-loads seller + photos, marks `isSaved` for buyers, and returns `{items, total, page, pageSize, pages}`.

Failure handling: bad query values (e.g. `pageSize=100`) → 422; not logged in → 401.

## User logs in (web side, still fake until Phase 6)
1. `flow/src/pages/Login.jsx` → `handleSubmit()` → `useAuth().login()`.
2. `flow/src/context/AuthContext.jsx` → `login()` checks `DEMO_ACCOUNTS` in `src/data/users.js`, then `persist()` saves the user to localStorage.
3. `ProtectedRoute.jsx` routes by `user.role`.

Phase 6 replaces step 2 with `POST /api/auth/login` via `src/api/client.js`.
