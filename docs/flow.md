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
2. `routers/ai.py` → `describe_lot()` → `services/ai_service.py` → `describe()`.
   - With a key, `_call_openai()` sends the stored JPEG + the seller's details via `responses.parse(text_format=AIListingDraft)`.
   - The result is tidied and its price clamped by `services/pricing.py` → `suggest_price()`.
   - No key, an error or a refusal → `_fallback()` (rule-based).
   - The draft is signed by `services/draft_tokens.py` → `sign_draft()` and returned with `draftToken`.
3. `routers/listings.py` → `create_listing()` checks `is_our_photo()`, verifies `aiDraftToken` (`read_draft()` → `ai_raw`, `kept_unedited()` → `ai_kept`), converts ₹ to paise (`services/money.py`), stores the lot + primary `ListingPhoto`, and returns `to_listing_out()` (camelCase, `ListingCard` shape).

Failure handling: a bad file → 413/415 with a readable `detail`; a photo URL we didn't issue → 422; a non-seller → 403.

## Buyer buys a lot (API side, Phase 3)
1. `routers/orders.py` → `place_order()` → `services/orders.py` → `place_order()`.
   - `release_expired_reservations()`, then either resume the buyer's own unpaid order, or call `reserve_listing()`: one conditional UPDATE, so only one buyer wins.
   - `order_amounts()` computes the amount, 5% fee and payout. The Order + "placed" event are flushed.
   - `services/payments.py` → `create_gateway_order()` (Razorpay `order.create`, or `sim_order_…`). Then `Payment` is saved and committed.
   - Returns `CheckoutOut` (gateway order id, public key id, `amountPaise`, `reservedUntil`, prefill).
2. Paying happens in `routers/payments.py`:
   - `verify_payment()` verifies the HMAC using the stored gateway order ID and fetches the payment from Razorpay.
   - `razorpay_webhook()` verifies the raw-body HMAC before processing an event. Both paths check the gateway order, payment ID, amount, currency and provider status.
   - `simulate_payment()` uses the active demo reservation and the same paid and failed transitions. A repeat of a completed payment returns the original receipt. An ended hold returns 409, and configured Razorpay blocks the simulator.
3. An authorized payment stays pending and buyer order detail can recheck it. Confirmed capture locks the listing, order and payment before marking them paid and sold. Replays leave the timeline and notifications intact. A late capture can claim an available lot or require an admin refund.

Failure handling:
- lot taken → 409
- Gateway order creation unavailable → 502 and reservation rollback. A temporary confirmation lookup failure → 503 and the checkout keeps checking.
- bad signature → 400 and nothing changes
- a stranger's order → 404

## An order moves after payment (API side, Phase 4)
1. `routers/orders.py` → `change_status()` → `services/orders.py` → `get_order_for()` (party or admin, else 404).
2. `services/fulfilment.py` → `move()`:
   - `order_rules.check_move()` (409 illegal / 403 wrong person)
   - for refunds: `payments.refund_payment()` **first** (502 → nothing changed)
   - stamps the `*_at` time, puts the lot back on sale where needed (`_put_back_on_sale`)
   - `_event()` + `_notify()` (`services/notifications.py`), then one commit
3. The response is `to_order_detail(order, viewer)`, carrying contacts only if `contacts_visible()`, plus `needsRefund` and the viewer's `allowedActions`.

## Delivery → impact → dashboards (API side, Phase 5)
1. `fulfilment.move(... delivered)` → `services/impact.py` → `record_impact()`: one row per order, same commit.
2. `routers/dashboard.py` → `services/dashboard.py`:
   - `seller_summary()` / `buyer_summary()` aggregate the user's orders, listings, impact rows and saves in Python
   - `seller_chart()` / `buyer_chart()` bucket by UTC month
   - `activity()` = the latest notifications
   - `public_stats()` = sums over all impact rows (no login)
3. `POST /seller/withdraw` settles delivered + pending payouts. `GET /seller/report.csv` streams a UTF-8 BOM CSV.

## Matched for you (API side, Phase 5)
1. `routers/listings.py` → `matched_for_me()` → `services/matching.py` → `matched_listings()`: score every live lot, keep score > 0 (else the newest, `fallback`).
2. The response adds `matchScore`, `matchReasons` and the buyer's `myFeedback`. `POST /listings/{id}/match-feedback` stores 👍/👎.
3. When a lot goes live (`create_listing`, or `update_listing` draft→live), `notify_matching_buyers()` alerts buyers scoring ≥ 0.4.

## Buyer browses (API side, Phase 1)
1. `routers/listings.py` → `browse()` builds one SELECT: `live` only + optional fibre / weightClass / grade filters + one `LIKE` group per search word across title, description, fibre, colour, weave and tags.
2. `_page()` counts, applies the sort (`ORDER_BY`, ties broken by id), eager-loads seller + photos, marks `isSaved` for buyers, and returns `{items, total, page, pageSize, pages}`.

Failure handling: bad query values (e.g. `pageSize=100`) → 422; not logged in → 401.

## User logs in (web side, still fake until Phase 6)
1. `flow/src/pages/Login.jsx` → `handleSubmit()` → `useAuth().login()`.
2. `flow/src/context/AuthContext.jsx` → `login()` checks `DEMO_ACCOUNTS` in `src/data/users.js`, then `persist()` saves the user to localStorage.
3. `ProtectedRoute.jsx` routes by `user.role`.

Phase 6 replaces step 2 with `POST /api/auth/login` via `src/api/client.js`.
