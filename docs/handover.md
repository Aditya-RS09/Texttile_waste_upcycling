# Handover

## Current state
_Rewrite this section each time. Last updated: 2026-10-28 · claude-opus-5-5_
- **Working on:** the "one go" plan for all remaining work (`implementation-plan.md` → "Remaining work"). PRs #1–#9 are merged. Phases 7 (PR #10), 8 (PR #11), 9 (PR #12) and 10 (shell, settings, admin, polish) are done in their PRs. Next: Phase 12 (ship kit).
- **Done:** backend Phases 1–5, Flutter Phase 11, web Phase 6 (+ its browser checks, which found and fixed a 360 px overflow), web Phases 7, 8, 9 and 10. The web app has no fake data left (`src/data/` deleted).
- **Next step:** Phase 12 on `ship/demo-kit` (more demo lots, top-level README, demo script, Postman collection, deploy config), stacked on `web/shell-admin`.
- **Blocked on / open questions:**
  - Confirm or edit `constraints.md` (draft).
  - Phase 12 items that need you: real MySQL, hosting accounts + deploy OK, Razorpay test keys, OpenAI key, a real phone for the APK.
  - CO₂ and new-fabric price sources from Aditya.
- **Gotchas:**
  - No MySQL or Docker on this Mac: tests and local runs use SQLite. Check on real MySQL before the demo.
  - Use `/opt/homebrew/bin/python3.12` (system `python3` is 3.9); the venv is `backend/.venv`.
  - Local run for browser checks: `cd backend && rm -f dev.db && DATABASE_URL=sqlite:///./dev.db .venv/bin/alembic upgrade head && DATABASE_URL=sqlite:///./dev.db .venv/bin/python -m scripts.seed`, then `uvicorn app.main:app --port 8000 --reload`, and `cd flow && npx vite --port 3000`. Without `--reload`, backend edits need a restart.
  - playwright-cli `goto` on the Post scrap page mid-draft triggers the "Leave site?" prompt (by design); `dialog-accept` it.
  - Seed data has only 4 live lots; Phase 12 adds more.
  - Flutter: Android SDK installed, no emulator image, no Xcode.

## Session log
_Newest first. One short entry per session._

### 2026-10-28 (Phase 11) · claude-opus-5-5
- **What changed:** new `mobile/` Flutter app: login, my listings, post scrap (photo → draft → publish), my orders, order detail with "Mark picked up".
  - Tests: 20 widget/client tests + a live API journey test.
  - Checked: a web build driven in Chrome with playwright-cli; a debug APK built.
- **Why:** the brief's mobile app; the PPT's "same account on web and mobile" and "post in under 60 s". The run in Chrome took 34 s.
- **Left unfinished:** a real-device run (no emulator image here) and an iOS build (no Xcode).

### 2026-10-28 (Phase 5) · claude-opus-5-5
- **What changed:**
  - impact records on delivery (+ seed back-fill)
  - seller/buyer summary, chart and activity with real deltas; public stats
  - matching with reasons + 👍/👎 + publish alerts
  - profile PATCH + score; simulated withdraw; CSV report
  - migration 0003; seeded activity history; 21 new tests (131 total)
- **Why:** "waste saved and money earned are measured automatically", with no fake numbers anywhere.
- **Left unfinished:** CO₂ / % saved stay `null` until Aditya gives cited factors; the web dashboards are still on fake data until Phase 9.

### 2026-10-28 (Phase 4) · claude-opus-5-5
- **What changed:**
  - order state machine (`order_rules.py`) + `move()`, with gateway refunds, relisting and per-viewer `allowedActions`
  - contact reveal after payment
  - notifications service + API, wired into the Phase 3 paths
  - admin units list + verify
  - migration 0002; 29 new tests (110 total)
- **Why:** the brief's "logistics coordination", a working 🔔, and someone (the admin) who runs delivery and refunds.
- **Left unfinished:** impact records on delivery (Phase 5). The web screens for all of this are Phases 9–10.

### 2026-10-28 (Phase 3) · claude-opus-5-5
- **What changed:** orders + payments: atomic 15-min reservation, server-side amounts, a Razorpay/simulated gateway, verify + webhook signature checks, idempotent `mark_paid`, lazy expiry, late-payment handling, role-scoped order reads; 26 new tests (81 total).
- **Why:** buying is the core transaction, and the PPT promises "0 false PAID".
- **Left unfinished:** a real Razorpay test-mode run with a webhook (needs keys + a public URL). The admin refund action is Phase 4.

### 2026-10-28 (Phase 2) · claude-opus-5-5
- **What changed:** `/api/ai/describe` with an OpenAI structured-output call + rule-based fallback; pricing guardrails; signed draft tokens → `ai_kept` on publish; seeded `reference_prices`; 17 new tests (55 total).
- **Why:** the core "one photo → priced listing" feature, working without keys, with an honest "AI kept" metric.
- **Left unfinished:** a real OpenAI call (no key here). Reference new-fabric prices and CO₂ factors are 0 until cited sources exist.

### 2026-10-28 (Phase 1 + 6) · claude-opus-5-5
- **What changed:** Phase 1: `services/storage.py`, `routers/uploads.py`, `routers/listings.py`, `schemas/listing.py`, 22 new tests; updated flow.md, decisions.md, BACKEND_PLAN.md and backend/README.md.
- **Why:** unblocks the Post scrap / Browse / My listings / Saved screens and the Flutter app.
- **Left unfinished:** Phase 6 is waiting as a session card for you to start. Phase 2 is next here.

### 2026-10-28 · claude-opus-5-5
- **What changed:** added the planning docs (PRD, TRD, UI/UX brief, app flow, backend schema, implementation plan) and the living docs (handover, decisions, architecture, flow, draft constraints, `bugs/`, `features/`).
- **Why:** the user asked for the whole project end to end, and the global rules require planning docs first. Scope decisions: a thin Flutter app, keep the design, fallbacks for AI and payments.
- **Left unfinished:** all build phases (1–12) wait for plan approval.

### 2026-10-17 · claude-opus-5-5
- **What changed:** analysed the project and PPT, wrote `BACKEND_PLAN.md` and `REVIEW_NOTES.md`, and built the backend scaffold (PR #1, merged).
- **Why:** the user took on the backend; Aditya needed review notes.
- **Left unfinished:** every feature beyond auth.
