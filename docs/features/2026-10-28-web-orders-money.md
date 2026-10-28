# Feature: orders, money, impact pages + live dashboards (Phase 9)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
Everything after "paid" is visible and actionable on the web: orders with a timeline, the moves each role may make, the seller's money (withdraw + CSV), the buyer's payments, and impact. Both dashboards and the login page now show only real numbers.

## Approach
- **Backend: `GET /api/impact`** (`services/dashboard.impact_report`), role-scoped (a seller's sales, a buyer's purchases, an admin's everything). It's built only from `impact_records`: totals, by fibre, by month (6) and the newest 20 records. CO₂ and buyer savings are `null` while the reference factors are placeholders. `ImpactRecord.order` is a new read-only relationship (no column, no migration; `alembic check` is clean).
- **Orders** (`/seller/orders`, `/buyer/orders`; `OrdersPage` takes a `role` prop, ready for the admin in Phase 10): status tabs in the URL. `OrderList` is one markup that renders as table rows on desktop and stacks into cards under 660 px; the whole row is a link.
- **Order detail** (`OrderDetail`):
  - money breakdown, timeline from `events`, and the other party's contacts (only once the API reveals them)
  - **buttons drawn only from `allowedActions`**, each behind a confirmation
  - the buyer's unpaid order gets "Pay now · mm:ss left", which reuses the Phase 8 checkout and counts down live
  - a "Refund needed" banner
- **Earnings** (`/seller/earnings`): ready / on the way / earned / average price, a payout row per sale, and **Withdraw** (confirm, labelled as simulated) → `POST /seller/withdraw`. **Download report** → `GET /seller/report.csv`, fetched with the token (`lib/download.js`).
- **Payments** (`/buyer/payments`): every order's method, gateway payment id and status, plus totals.
- **Impact** (`/seller/impact`, `/buyer/impact`): KPIs, kg per month, by-fibre bars, the records table, and a plain note on why CO₂ shows "—".
- **Dashboards:** every tile, delta, chart, table and feed comes from `summary/chart/activity`, `/orders` and `/listings/mine|matched`. Growth deltas are green; context lines ("of 12 AI drafts · target 85%") are muted. `null` → "—". "Complete profile" uses the API's `profileMissing`.
- **Login** proof numbers from `/public/stats` (e.g. "31.9 kg | ₹8,872 | 5").
- `rupees(…, {decimals:true})` now prints paise as 2 digits ("₹3,613.80").

## Changes
| File | What changed |
|---|---|
| `backend/app/schemas/dashboard.py`, `services/dashboard.py`, `routers/dashboard.py`, `models/impact.py` | `GET /api/impact` (+ `ImpactRecord.order` relationship) |
| `backend/tests/test_impact_dashboard.py` | 2 tests: scoping and totals, growth on delivery |
| `flow/src/pages/OrdersPage.jsx`, `OrderDetail.jsx`, `SellerEarnings.jsx`, `BuyerPayments.jsx`, `ImpactPage.jsx` | new pages |
| `flow/src/components/OrderList.jsx`, `ActivityFeed.jsx`; `lib/download.js`, `lib/greeting.js` | new |
| `flow/src/pages/SellerDashboard.jsx`, `BuyerDashboard.jsx` | rewritten on the API (no `src/data` imports) |
| `flow/src/pages/Login.jsx` | live proof numbers |
| `flow/src/components/StatCard.jsx`, `lib/format.js` | `muted` deltas; 2-digit paise |
| `flow/src/App.jsx`, `components/DashboardLayout.jsx`, `styles/global.css` | routes, 6 more menu items, order/timeline/contact styles |

## Test checklist
- [x] `pytest`: **134 passed** (2 new); `alembic check`: no changes; `vite build` passes
- [x] `grep`: no page imports `src/data/` except Login's demo-account hints (removed in Phase 10)
- [x] playwright-cli, Chrome, on the seeded API:
  - [x] Login shows "31.9 kg | ₹8,872 | 5", matching `/public/stats`
  - [x] Seller dashboard: 22 kg · ₹5,016 · 1 live ("2 added this week") · AI kept "—" ("no AI drafts yet · target 85%"); 5 newest orders; activity "6 min ago"
  - [x] Seller orders → Paid tab → ORD-2292 → buyer phone shown (paid) → **Mark picked up** (confirm) → timeline gains "Picked up", no more buttons; the admin moves it via the API → after a reload the timeline shows "In transit > Delivered" and the payout shows "Not yet withdrawn"
  - [x] Earnings: ready ₹2,337 → Withdraw (confirm) → toast "₹2,337 withdrawn for ORD-2292 (simulated)." → ₹0, button disabled
  - [x] Download report → `reweave-report-2026-10-28.csv` saved (header row + one row per order)
  - [x] Seller impact: 28 kg, 2 orders, CO₂ "—", ₹7,353; Cotton 22 kg, Linen 6 kg; records ORD-2292, ORD-2291
  - [x] Buyer: hero "100% of your rated matches were useful"; Buy → Not now → My orders shows ORD-2296 "Awaiting payment" → detail: "Pay now · 14:54 left" + "Cancel order", factory contacts hidden → Pay → **Paid**, factory phone shown
  - [x] Payments: 8 rows with method and `sim_pay_…` ids; Impact 37.9 kg, 3 orders, savings "—" with the note
  - [x] 360 px: no horizontal scroll on all 10 seller/buyer pages and on login; orders render as cards
- [ ] Not checked: real Razorpay payment ids (test keys), and the admin side in the UI (Phase 10)

## Rollback
Revert the PR. `GET /api/impact` is a new endpoint and the relationship isn't a column, so nothing else depends on them.
