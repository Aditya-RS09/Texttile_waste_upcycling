# Handover

## Current state
_Rewrite this section each time. Last updated: 2026-10-28 · claude-opus-5-5_
- **Working on:** Phase 11 (Flutter seller app) is done and its PR is open (stacked on Phase 5). All backend phases (1–5) + mobile are done. Phase 6 is in PR #4 and still needs its browser checks.
- **Done:**
  - PR #1 (merged 17 Oct): backend scaffold, all tables, auth, seed, 16 tests, `BACKEND_PLAN.md`, `REVIEW_NOTES.md`
  - PR #2 (open): planning + living docs; implementation plan approved 28 Oct
  - Phase 1 (PR open, branched from PR #2): photo upload + listings browse/CRUD/saves, 38 tests passing
- **Next step:** the web lane: Phase 6 checks (PR #4), then Phases 7–10 (seller screens, buyer screens, orders/money pages + live dashboards, shell/admin/polish). Then Phase 12 (MySQL, deploy, demo kit). Also outstanding:
  - install the APK on a real Android phone and time a real camera post
  - the playwright-cli checks for PR #4
  - real-key tests for OpenAI and Razorpay (test mode + a public webhook URL)
  - merging the PR stack (#2 → #3 → #5 → Phase 3)
- **Blocked on / open questions:**
  - Confirm or edit `constraints.md` (draft).
  - Hosting accounts (Railway/Vercel?) for Phase 12.
  - CO₂ and price reference sources from Aditya.
  - Is Aditya still editing `flow/`?
- **Gotchas:**
  - No MySQL or Docker on this Mac: tests and local runs use SQLite. Check on real MySQL before the demo.
  - Use `/opt/homebrew/bin/python3.12` (system `python3` is 3.9); the venv is `backend/.venv`.
  - Flutter: the Android SDK **is** installed (`flutter build apk` works), but there's no emulator image; no Xcode, so no iOS/macOS builds. Check the app with `flutter build web` + playwright-cli (semantics are always on in web builds).
  - The installed `openai` SDK is v3.x, so check its API in Context7 before Phase 2.
  - Seed data has only **4 live lots** (1041, 1018, 1007, 998); the rest are sold or reserved by seeded orders. Browse looks sparse until sellers post more; consider extra seed lots before the demo.
  - Tests mint JWTs directly in the `seeded` fixture (bcrypt logins made the suite 5× slower). Login itself is covered in `test_auth.py`.
  - Branch stacking: Phase branches start from `docs/planning` (PR #2). Once #2 merges, their PR diffs shrink to just their own changes.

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
