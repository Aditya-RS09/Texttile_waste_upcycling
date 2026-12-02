# Handover

## Current state
_Last updated 2026-12-02 · GPT-6_

- **Review order** — baseline PR #15 from `ship/demo-kit` into `main`, listing photo PR #16, then the Razorpay follow-up. Details and rollback are in [the release handover](release-handover.md).
- **Verified** — 148 backend tests, 30 no-key demo API checks on Docker/MySQL 8, separate MySQL concurrent-reservation and capture test, image persistence after an API restart, React production build, Playwright photo and mocked checkout journeys, Flutter analyzer and 21 Flutter tests including the local API integration.
- **Aditya** — configure hosting and Razorpay test credentials, test the live provider webhook and refund, and test Android camera posting on a phone. The real OpenAI run, staged performance and school evidence need the inputs listed in the [release handover](release-handover.md). The [review notes](REVIEW_NOTES.md) track the PPT, report and reference material.
- **Offline rehearsal** — follow the root README with an isolated SQLite database and empty provider settings. The seed command loads 18 lots. Use `--reset` only on a disposable demo database.

## Session log
_Newest first. One short entry per session._

### 2026-12-02 · GPT-6

- Opened the baseline and photo reviews. Completed and verified credential-ready Razorpay test checkout and the release runbook.
- Kept the key-free demonstration available. Hosted endpoints, the real provider accounts, phone hardware and school measured outcomes are pending.

### 2026-10-28 (remaining work in one go: Phases 7–10, 12) · claude-opus-5-5
- **What changed:**
  - wrote the remaining-work plan
  - ran the Phase 6 browser checks (fixed a 360 px overflow)
  - built every web screen for sellers, buyers and the admin (`src/data/` deleted)
  - added `GET /api/impact`, `q` on `/listings/mine`, and the admin password-reset script
  - ship kit: 8 more demo lots, README, demo script, Postman collection + runner, Dockerfile, Vercel config
  - 5 stacked PRs (#10–#14)
- **Why:** the user merged #1–#9 and asked to plan and finish all the remaining work in one go.
- **Left unfinished:** everything that needs accounts, keys or hardware (deploy, real MySQL, Razorpay/OpenAI keys, a real phone), plus Aditya's report and PPT items.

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
