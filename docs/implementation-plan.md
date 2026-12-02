# Implementation plan: Reweave (PRJ_53)

_Last updated: 2026-10-28 (remaining-work plan added) · claude-opus-5-5_

## Completion release · 2026-12-02 · GPT-6

1. Open the `ship/demo-kit` baseline PR into `main`. Stack the photo PR on the baseline and the Razorpay PR on the photo PR so each diff is reviewable. Maintainers merge in that order and retarget the next PR to `main` if needed.
2. Reuse the photo upload and listing endpoints. Share preview and image fallback behavior, retain unsaved edits on failure, and reuse a successful upload on save retry. Verify seller replacement and buyer loading in Playwright. Roll back with the photo PR revert. Existing uploads and listing image fields are compatible.
3. Keep the existing checkout contract. Confirm captured payments through Razorpay using the stored order ID, amount and currency. Serialize callback and webhook state changes, recover pending confirmation through the order view, and preserve the no-key demonstration. Verify with mocked gateway tests and both SQLite and MySQL where available. Roll back before enabling gateway traffic by reverting the payments PR. After enabling it, stop new checkout and reconcile outstanding captures and refunds before reverting. Keep the provider configuration available for reconciliation.
4. Build and test on a disposable Docker and MySQL setup. Record results, rollout and rollback in the handover. Aditya configures test credentials and hosting, runs the real provider and phone checks, and completes the PPT and evidence checklist.

### No-key payment demo

Use the existing simulator when all three Razorpay settings are empty. Label checkout, decline and receipt as demo actions. Keep the ordinary reservation, fulfilment and refund flow, and check the buyer's hold under the order lock before applying a new simulated result. Verify success, decline and retry, expiry, cancellation and the full no-key journey. Revert the demo change to roll it back.

Each phase is **one PR** off `main`, small enough to review in one sitting, and ends in something that runs. Default rollback for every phase: revert its PR; if it added a migration, `alembic downgrade` to the previous revision first. Phases in the same lane run one after another; the backend, web and mobile lanes can overlap once their dependencies have merged.

Target: everything merged by **9 Nov**, which leaves 10–12 Nov for the demo dry-run before the ~13 Nov viva.

## Phase 0: Backend scaffold + auth ✅
- Done in PR #1 (merged 17 Oct): models, migration, auth, seed, 16 tests.

---
## Lane A: backend

## Phase 1: Listings core
- **Goal:** sellers can create and manage lots; buyers can browse them.
- **Changes:** `POST /uploads/photo` (type/size check, Pillow resize + thumbnail, `storage.save`); listings CRUD (owner-only edit/withdraw); browse with fibre, weightClass, grade, `q`, sort (newest, price ↑↓, heaviest) and pagination; detail (views +1); `/listings/mine`; save/unsave + `/saved`; camelCase `ListingOut` with nested `factory`.
- **Test checklist:**
  - [ ] a non-owner can't edit or withdraw (403)
  - [ ] browse filters, sorts and paginates correctly
  - [ ] uploads of the wrong type or over 5 MB are rejected
  - [ ] saving twice doesn't double-count
- **Status:** ✅ merged (PR #3)

## Phase 2: AI describe + pricing
- **Goal:** one photo + three inputs → a complete draft, even with no API key.
- **Changes:** `services/ai_service.py` (OpenAI vision + structured output, with the SDK API checked in Context7 first; timeout); `services/pricing.py` (reference price × grade, clamps the AI price); rule-based fallback draft; dominant-colour swatch; `ai_raw` and `ai_kept` on publish; seed `reference_prices` (placeholders flagged "TBD source").
- **Test checklist:**
  - [ ] no key → fallback draft
  - [ ] mocked AI error → fallback draft
  - [ ] an absurd AI price gets clamped
  - [ ] `ai_kept` is true only when the title and description weren't edited
- **Status:** ✅ merged (PR #5)

## Phase 3: Orders + payments
- **Goal:** buy a lot safely; "0 false PAID".
- **Changes:** `POST /orders` (atomic reserve, server-side amount, Razorpay order or a simulated one); `POST /payments/verify` (signature + amount check, idempotent); `POST /payments/webhook` (raw-body signature); `POST /payments/simulate` that exists **only** when no Razorpay keys are set; reservation expiry → lot `live`, order `cancelled`; `GET /orders` (role-scoped), `GET /orders/{id}`.
- **Test checklist:**
  - [ ] 2 buyers race for 1 lot → exactly 1 order
  - [ ] valid signature → paid
  - [ ] tampered signature → 400 and still `placed`
  - [ ] webhook replay changes nothing
  - [ ] the simulate route returns 404 when keys are set
  - [ ] an expired reservation is released
- **Rollback:** also empty `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` to fall back to simulated payments.
- **Status:** ✅ merged (PR #6)

## Phase 4: Fulfilment, admin, notifications
- **Goal:** orders move to delivered and everyone hears about it.
- **Changes:** status state machine + who may make each move; `order_events` on every move; seller "picked up"; admin endpoints (verify unit, in transit, delivered, refund); notifications service + `GET /notifications`, `POST /notifications/read`; contact details revealed after payment; migration adding `in_transit_at` and `refunded_at`.
- **Test checklist:**
  - [ ] illegal jumps → 409
  - [ ] the wrong role → 403
  - [ ] every move writes an event and a notification
  - [ ] the buyer's phone is hidden before payment
- **Status:** ✅ merged (PR #7)

## Phase 5: Impact, dashboards, matching, money
- **Goal:** every number on every dashboard is real.
- **Changes:**
  - an impact record on delivery (exactly once)
  - `/seller/summary|chart|activity`, `/buyer/summary|chart|activity` with the same field names as `dashboard.js`
  - `/public/stats`
  - `/listings/matched` scoring, plus a `match_feedback` table and endpoint
  - `PATCH /users/me` + profile score
  - `POST /seller/withdraw` (simulated settle) and `GET /seller/report.csv`
- **Test checklist:**
  - [ ] impact rows = delivered orders
  - [ ] summary numbers match hand-computed seed values
  - [ ] the CSV opens in Excel
  - [ ] withdraw settles only delivered payouts
- **Status:** ✅ merged (PR #8)

---
## Lane B: web (`flow/`)

## Phase 6: API layer + real auth (can start now; needs only Phase 0)
- **Changes:** `axios` + `src/api/client.js` (token, 401 → logout, error helper); Vite proxy; `AuthContext` on the real API with "keep me logged in"; remove `DEMO_ACCOUNTS` (demo chips stay, filling in the seeded emails); a shared loading/empty/error component; toast component; fix 404 routing; bottom tab bar under 660 px.
- **Test checklist (playwright-cli):**
  - [ ] signup → dashboard
  - [ ] logout → login
  - [ ] a wrong password shows the server message
  - [ ] a refresh keeps the session
  - [ ] no horizontal scroll at 360 px
- **Status:** code merged (PR #4); the browser checks above run at the start of Phase 7

## Phase 7: Seller screens (after Phases 1–2)
- **Changes:** Post scrap (photo picker, AI draft, edit, publish), My listings (status filter, edit, withdraw + confirm), Edit listing; `ListingCard` shows the real photo.
- **Test checklist:**
  - [ ] post a lot end to end in < 60 s (stopwatch)
  - [ ] edit and withdraw work
  - [ ] the fallback notice shows when there's no key
- **Status:** not started

## Phase 8: Buyer screens (after Phases 1 and 3)
- **Changes:** Browse (filters, sort, search, pagination, URL-synced), Listing detail, Saved lots, Checkout (Razorpay Checkout.js or the simulated dialog), success state, 409 "just sold" handling.
- **Test checklist:**
  - [ ] filter + sort + search combined
  - [ ] buy → paid end to end in simulated mode
  - [ ] a second buyer sees "just sold"
- **Status:** not started

## Phase 9: Orders, money and impact pages + live dashboards (after Phases 4–5)
- **Changes:** Orders list + detail with timeline (both roles; seller "Mark picked up"); Earnings (withdraw, CSV download); Payments; Impact pages; both dashboards on real endpoints (KPIs, chart, activity, deltas); Login page proof numbers from `/public/stats`.
- **Test checklist:**
  - [ ] no number in the UI comes from `src/data/` (grep)
  - [ ] the CSV downloads
  - [ ] the timeline updates after admin moves
- **Status:** not started

## Phase 10: Shell, settings, admin, polish
- **Changes:** notifications dropdown (unread count, mark read), working top search, Settings (profile, GST/pickup address, interests), "Complete profile" + "Match preferences" links, Admin pages (units, orders), dev forgot-password, accessibility labels, a responsive pass on every page (360/768/1280), delete `src/data/`.
- **Test checklist:**
  - [ ] playwright-cli walk-through of every sidebar item for all 3 roles, at 3 widths, with screenshots
  - [ ] keyboard-only login + post
- **Status:** not started

---
## Lane C: mobile

## Phase 11: Flutter thin app (after Phases 1–2; can run alongside Lane B)
- **Changes:** new `mobile/` Flutter project; login (same API, secure token storage); my listings; post scrap with camera/gallery → AI draft → publish; my orders (read-only + "picked up"); API base URL from `--dart-define`.
- **Test checklist:**
  - [ ] `flutter analyze` and `flutter test` clean
  - [ ] runs in Chrome/macOS against the local API
  - [ ] the same seller account sees the same lots on web and mobile
- **Status:** ✅ merged (PR #9)

---
## Lane D: ship

## Phase 12: MySQL check, deploy, demo kit (after everything)
- **Changes:** run migrations + seed on real MySQL; deploy the API + DB (Railway) and the web app (Vercel) after your OK; a Razorpay test-mode run with a public webhook; Postman collection; top-level README; a demo script for the viva; update `REVIEW_NOTES.md`.
- **Test checklist:**
  - [ ] the full demo script on the deployed URLs
  - [ ] a tampered-signature test against the deployed API
  - [ ] page timings < 2 s
- **Rollback:** the hosts keep the previous deploy; redeploy it.
- **Status:** not started

## Out of scope for now
- A real delivery-partner API, real payouts, live Razorpay
- Buyer flows in the mobile app, iOS/Android store builds
- Email/SMS, chat, ratings, dark mode, multiple languages

---
## Remaining work: the "one go" plan (written 2026-10-28, after PRs #1–#9 merged)

Everything backend and mobile is merged. What's left is the web app (it still shows 4 screens, mostly on fake data) and the ship kit. One PR per phase, **stacked** (each branch starts from the previous one) because every web phase touches `App.jsx` and the sidebar menu. Merge them in order.

| # | Branch | What it delivers | Backend change |
|---|---|---|---|
| 6✓ | (inside 7) | browser checks for the merged auth work | none |
| 7 | `web/seller-screens` | Post scrap, My listings, Edit listing, shared helpers | `q` on `/listings/mine` (additive; moved up from Phase 10 because My listings uses it) |
| 8 | `web/buyer-screens` | Browse, Listing detail, Saved, Checkout (Razorpay or simulated) | none |
| 9 | `web/orders-money` | Orders + detail (both roles), Earnings, Payments, Impact, live dashboards, login stats | new `GET /api/impact` (additive) |
| 10 | `web/shell-admin` | 🔔 dropdown, top search, Settings, Admin units/orders, forgot password, delete `src/data/`, responsive pass | `scripts/reset_password.py` (CLI only) |
| 12 | `ship/demo-kit` | more demo lots, top-level README, demo script, Postman collection, deploy config, review-notes update | seed data only |

### Shared building blocks (Phase 7, reused by 8–10)
- `src/lib/format.js`: ₹ with Indian grouping, "₹1.86 L", kg, "2 h ago", dates.
- `src/lib/labels.js`: order/payment/listing status → text + badge tone (moved out of `src/data/`).
- `src/hooks/useApi.js`: one hook for "load, show loading/empty/error, reload".
- `components/ConfirmDialog.jsx` (accessible modal), `components/Pager.jsx`, `components/ListingForm.jsx` (the draft/edit form used by Post and Edit), `ListingCard` shows the real photo with the swatch as fallback.
- The sidebar's `to: null` "soon" items get real routes phase by phase; the "soon" mechanism is deleted in Phase 10.

### Phase 7 detail: seller screens
- `/seller/post`: photo (drag-drop, file picker, `capture` for phone cameras) + weight, fibre, colour → **Generate listing** (`/uploads/photo` → `/ai/describe`) → editable draft (fallback / price-adjusted notices) → **Publish** or **Save as draft** (`POST /listings` with `aiDraftToken`) → toast "L-xxxx is live · posted in N s" → My listings. Leaving with unsaved work asks first.
- `/seller/listings`: status tabs in the URL (`?status=`), grid, pagination; per card: Edit, Withdraw (confirm), Publish (drafts).
- `/seller/listings/:id/edit`: same form, prefilled; replace photo; 409 → "this lot is sold and can't be edited".
- Seller dashboard hero buttons and "View all" go to these pages (the dashboard numbers go live in Phase 9).
- **Checks:** post end to end in < 60 s (stopwatch); edit + withdraw; fallback notice without a key; 360 px.
- **Status:** done, PR open (see `features/2026-10-28-web-seller-screens.md`)

### Phase 8 detail: buyer screens
- `/buyer/browse`: fibre / weight / grade filters, sort, search, pagination, all in the URL; "Clear filters" empty state.
- `/buyer/listings/:id`: photo, every field, factory card, ♡ save, **Buy for ₹X**.
- Checkout: `POST /orders` → the server says the mode. `razorpay`: load Checkout.js on demand → `POST /payments/verify`. `simulated`: an honest "Simulated payment" dialog → `POST /payments/simulate` (success or failure). Closing it leaves the order unpaid, with a countdown to the reservation end. 409 → "Someone just bought this" + refresh.
- `/buyer/saved`: saved lots, unsave, sold ones marked.
- **Checks:** filter + sort + search combined; buy → paid in simulated mode; a second buyer gets "just sold"; 360 px.
- **Status:** done, PR open (see `features/2026-10-28-web-buyer-screens.md`)

### Phase 9 detail: orders, money, impact, live dashboards
- Backend: `GET /api/impact` → totals, by fibre, by month and recent records, from `impact_records` only (role-scoped); tests.
- `/seller/orders`, `/buyer/orders` (+ `/:id`): status tabs, table on desktop / cards on phones; detail with money breakdown, revealed contacts, timeline, and buttons only from `allowedActions` (seller: Mark picked up; buyer: Pay now / Cancel while unpaid). "Refund needed" banner.
- `/seller/earnings`: withdrawable / upcoming / settled, payout table, **Withdraw** (confirm, simulated), **Download report** (CSV with the auth header).
- `/buyer/payments`: payment history with gateway ids.
- `/seller/impact`, `/buyer/impact`: kg diverted, ₹ earned/saved, CO₂ ("—" with the reason while factors are placeholders), by-fibre bars.
- Both dashboards on `summary/chart/activity` (+ `matched`, `mine`, `orders`); every delta real, `null` → "—". Login proof numbers from `/public/stats`.
- **Checks:** grep shows no page imports `src/data/` numbers; CSV downloads; timeline updates after an admin move.
- **Status:** done, PR open (see `features/2026-10-28-web-orders-money.md`)

### Phase 10 detail: shell, settings, admin, polish
- 🔔 dropdown: unread count, list, mark one/all read, refresh every 60 s and on navigation.
- Top search: buyer → Browse `?q=`; seller → My listings `?q=` (the API side shipped in Phase 7); admin → Units `?q=`.
- `/seller/settings`, `/buyer/settings`: profile, state, GST, pickup address, interests (= match preferences), profile score + what's missing. "Complete profile" and "Match preferences" link here.
- Admin: Overview with live counts; `/admin/units` (filter, search, Verify/Unverify with a "ready" hint); `/admin/orders` (status tabs; In transit / Delivered / Refund / Cancel from `allowedActions`).
- `/forgot-password`: an honest help page (no e-mail channel in scope; the admin resets it with `backend/scripts/reset_password.py`), linked from Login.
- Delete `src/data/` (demo login hints move to `src/demoAccounts.js`); aria labels on icon buttons; responsive pass at 360 / 768 / 1280.
- **Checks:** playwright-cli walk-through of every menu item for all 3 roles at 3 widths, with screenshots; keyboard-only login + post.
- **Status:** done, PR open (see `features/2026-10-28-web-shell-admin.md`)

### Phase 12 detail: ship kit (what I can do without your accounts)
- Seed: 8 more live lots across fibres so Browse isn't sparse (`EXTRA_LISTINGS`; `seed --reset` stays the one command; the tests keep the original 10).
- Top-level `README.md`: what's in `backend/`, `flow/`, `mobile/`, docs, and a 5-minute quick start.
- `docs/demo-script.md`: the viva walk-through (accounts, clicks, what to say, fallback if Wi-Fi dies).
- `docs/postman/reweave.postman_collection.json`: login (saves the token), post, buy, pay, tampered signature (expects 400), deliver, dashboards. Generated by `make_collection.py`; `run_collection.py` runs it without Newman.
- Deploy config only: `backend/Dockerfile` (or Procfile) + `flow/vercel.json` (SPA rewrites), env-var table in the README.
- `REVIEW_NOTES.md`: mark what's now fixed.
- **Needs you (not started without your OK):** a real MySQL run (install MySQL locally or use Railway's), deploying to Railway/Vercel, Razorpay test keys + public webhook, an OpenAI key, installing the APK on a real phone.
- **Status:** the ship kit is done, PR open (see `features/2026-10-28-ship-demo-kit.md`); the items that need you are still open

### Rollback (all remaining phases)
Revert the phase's PR. Phases 9 and 10 add backend endpoints/params but no migrations, so a revert is enough. Phase 12's seed change only affects `seed --reset`.
