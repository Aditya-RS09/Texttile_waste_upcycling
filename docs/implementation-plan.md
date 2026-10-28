# Implementation plan: Reweave (PRJ_53)

_Last updated: 2026-10-28 · claude-opus-5-5_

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
- **Status:** done, PR open (see `features/2026-10-28-listings-core.md`)

## Phase 2: AI describe + pricing
- **Goal:** one photo + three inputs → a complete draft, even with no API key.
- **Changes:** `services/ai_service.py` (OpenAI vision + structured output, with the SDK API checked in Context7 first; timeout); `services/pricing.py` (reference price × grade, clamps the AI price); rule-based fallback draft; dominant-colour swatch; `ai_raw` and `ai_kept` on publish; seed `reference_prices` (placeholders flagged "TBD source").
- **Test checklist:**
  - [ ] no key → fallback draft
  - [ ] mocked AI error → fallback draft
  - [ ] an absurd AI price gets clamped
  - [ ] `ai_kept` is true only when the title and description weren't edited
- **Status:** done, PR open (see `features/2026-10-28-ai-describe.md`)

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
- **Status:** done, PR open (see `features/2026-10-28-orders-payments.md`)

## Phase 4: Fulfilment, admin, notifications
- **Goal:** orders move to delivered and everyone hears about it.
- **Changes:** status state machine + who may make each move; `order_events` on every move; seller "picked up"; admin endpoints (verify unit, in transit, delivered, refund); notifications service + `GET /notifications`, `POST /notifications/read`; contact details revealed after payment; migration adding `in_transit_at` and `refunded_at`.
- **Test checklist:**
  - [ ] illegal jumps → 409
  - [ ] the wrong role → 403
  - [ ] every move writes an event and a notification
  - [ ] the buyer's phone is hidden before payment
- **Status:** done, PR open (see `features/2026-10-28-fulfilment-admin.md`)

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
- **Status:** done, PR open (see `features/2026-10-28-impact-dashboards.md`)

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
- **Status:** not started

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
- **Status:** done, PR open (see `features/2026-10-28-flutter-seller-app.md`)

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
