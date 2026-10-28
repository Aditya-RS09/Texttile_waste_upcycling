# Feature: Impact, dashboards, matching, money (Phase 5)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
Every number on the seller and buyer dashboards and on the login page is real: "Waste saved and money earned are measured automatically" (PPT slide 6), plus "Matched for you", profile strength, withdraw and "Download report".

## Approach
- **Impact** (`services/impact.py`): `record_impact()` inside `fulfilment.move(... delivered)`, in the same commit; idempotent, with `UNIQUE(order_id)`.
  - kg = the order's weight; CO₂ = kg × the fibre's factor; ₹ saved = kg × new-fabric price − paid; earned = payout.
  - The seed back-fills records for its 2 delivered orders.
- **"Not available", never invented:** while a fibre's CO₂ factor or new-fabric price is the 0 placeholder, `co2SavedKg` and `avgSavingPercent` are `null`. They appear as soon as cited factors are put in `reference_prices`.
- **AI-kept %** counts only lots published from a real AI draft (`ai_raw.source == "ai"`), so the rule-based fallback doesn't inflate the metric. It's `null` until there are AI drafts; `aiDrafts` gives the base count.
- **Dashboards** (`services/dashboard.py`): computed in Python over the user's own rows, so SQLite and MySQL behave the same.
  - Field names match `dashboard.js`, plus the real deltas that were hard-coded in JSX: this-month figures, % change vs last month, added this week, withdrawable vs upcoming payout.
  - Charts are the last 6 UTC calendar months.
- **Matching** (`services/matching.py`):
  - score = 0.6 × the share of the buyer's interests found in the lot's tags/fibre + 0.25 × business type ∈ best buyers + 0.15 × same state, returned with its `matchReasons`.
  - Nothing matching → the newest lots, with `fallback: true`.
  - 👍/👎 (`match_feedback`) → `matchAccuracy`.
  - Going live (create, or draft → live) notifies buyers with a score ≥ 0.4.
- **Profile** (`services/profile.py`): the score is filled fields ÷ role fields; `profileMissing` drives "Complete profile".
  - `PATCH /api/users/me` has role-specific fields (GST + pickup address for sellers, interests for buyers) and validates the GSTIN.
  - A verified unit changing its GST is un-verified, and admins are told.
- **Money:** `POST /api/seller/withdraw` settles delivered + pending payouts (simulated; `payout_settled_at`). `GET /api/seller/report.csv` is UTF-8 with a BOM so Excel shows it correctly.
- **Seed:** a short, already-read notification history, so the activity feeds aren't empty on day one.
- **Migration `0003`:** the `match_feedback` table and `orders.payout_settled_at`.

## Changes
| File | What changed |
|---|---|
| `backend/alembic/versions/0003_match_feedback_and_payout_settlement.py` | new migration |
| `backend/app/models/listing.py`, `order.py`, `__init__.py` | `MatchFeedback`; `payout_settled_at` |
| `backend/app/services/impact.py`, `dashboard.py`, `matching.py`, `profile.py` | new |
| `backend/app/services/fulfilment.py`, `pricing.py` | impact on delivery; `reference_row()` |
| `backend/app/schemas/dashboard.py`, `schemas/listing.py`, `schemas/auth.py` | dashboard shapes; matched shapes; `pickupAddress`, `profileScore`, `profileMissing` on the user |
| `backend/app/routers/dashboard.py`, `users.py` | new |
| `backend/app/routers/listings.py` | `GET /listings/matched`, `POST /listings/{id}/match-feedback`, notify on going live |
| `backend/scripts/seed.py` | impact back-fill + activity history |
| `backend/tests/test_impact_dashboard.py`, `test_matching.py`, `test_profile.py` | 21 new tests |

## Test checklist
- [x] Impact rows = delivered orders (seed and after a live delivery); values correct; CO₂ / savings appear once real factors exist
- [x] Seller and buyer summaries equal hand-computed seed values field by field; the charts' month buckets are right
- [x] Activity = the latest notifications; dashboards are role-locked; public stats need no login
- [x] Withdraw settles only delivered payouts, once; a second call → 409
- [x] The CSV has a BOM, header and rows Excel can parse; newest first; amounts match
- [x] Matching scores + reasons for two buyers, the no-match fallback, feedback accuracy and overwrite, publish notifications (live yes, draft only when published)
- [x] Profile score / missing fields, GST validation + un-verify, role-specific fields, can't blank required fields or change email / role / verified
- [x] Migration 0003: up, down, up; `alembic check` clean; MySQL DDL rendered

## Proof
- `pytest`: **131 passed** (21 new), 23 s.
- Live HTTP on a fresh DB migrated 0001 → 0003:
  - **Before:** public stats 31.9 kg / ₹8,872.05 / 4 live; the seller summary matches the seed (avg ₹217.89/kg, profile 88%); the August chart bar is 42.9 kg; Kalaa's matches have reasons.
  - **After delivering a new order:** stats 44.4 kg, 3 deliveries; the seller's this-month figures are 12.5 kg and ₹2,315.62.
  - **Payouts and profile:** withdraw settles it, a second withdraw → 409; the CSV downloads with the right filename; adding a pickup address → profile 100%.
- Not run on real MySQL yet (Phase 12).

## Rollback
`alembic downgrade 0002`, then revert this PR. Impact rows written by deliveries are harmless to keep.

## Follow-ups
- Put cited CO₂ factors and new-fabric prices into `reference_prices` (open question for Aditya); the dashboards light up automatically.
- Phase 9: wire the React dashboards to these endpoints and delete `src/data/dashboard.js`.
