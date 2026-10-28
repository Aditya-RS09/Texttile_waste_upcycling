# Feature: AI describe + pricing (Phase 2)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
One photo plus weight, fibre and colour gives a complete, priced listing draft (PPT slide 13). It works with no OpenAI key, and the "AI descriptions kept without editing" figure (PPT target 85%) can be measured honestly.

## Approach
- **`services/ai_service.py`** sends the stored 1024 px JPEG and the seller's details to OpenAI using `client.responses.parse(..., text_format=AIListingDraft)` (openai v3 SDK, checked in Context7).
  - Timeout 20 s, 1 retry. The model is set by `OPENAI_MODEL` (default `gpt-5.5`).
  - No key, an error, a timeout or a refusal returns a **rule-based draft** with a notice.
  - The seller's fibre and colour always override the model's reading.
- **`services/pricing.py`:** expected price = reference price per kg × grade (A 1.15, B 1.00, C 0.70).
  - An AI price outside 0.5–1.75× is clamped and flagged (`priceAdjusted`).
  - Prices are rounded to ₹5; the range is the AI's (if sane) or ±8%.
  - The reference price comes from the `reference_prices` table, else built-in defaults.
- **`services/draft_tokens.py`:** `/ai/describe` returns the draft plus `draftToken`, a JWT of the draft signed with a **separate key** (it can't be used to log in).
  - On publish, `aiDraftToken` is verified.
  - `ai_raw` stores the signed draft; `ai_kept` = title and description unchanged.
  - A missing, forged or another seller's token → not counted (`null`).
- **Seed:** `reference_prices` rows from the pricing defaults. New-fabric price and CO₂ factor are **0 with source "PLACEHOLDER"** until Aditya supplies citations.

## Changes
| File | What changed |
|---|---|
| `backend/app/services/pricing.py` | new: fibre profiles, reference price lookup, grade multiplier, clamp, rounding |
| `backend/app/services/ai_service.py` | new: OpenAI structured-output call, tidy-up, rule-based fallback |
| `backend/app/services/draft_tokens.py` | new: sign/verify drafts, `kept_unedited()` |
| `backend/app/schemas/ai.py` | new: `DescribeIn`, `ListingDraft`, `DraftOut` (same field names as `ListingIn`) |
| `backend/app/routers/ai.py` | new: `POST /api/ai/describe` (seller) |
| `backend/app/routers/listings.py`, `schemas/listing.py` | `aiDraftToken` on create → `ai_raw`, `ai_kept` |
| `backend/app/services/storage.py` | `read_photo()` |
| `backend/app/core/config.py`, `.env.example` | `OPENAI_MODEL`, `AI_TIMEOUT_SECONDS` |
| `backend/scripts/seed.py` | seeds `reference_prices` |
| `backend/tests/test_pricing.py`, `test_ai.py` | 17 new tests |

## Test checklist
- [x] No key → fallback draft (title, price ₹195, range 180–210, notice)
- [x] Mocked AI error **and** refusal → fallback draft
- [x] Absurd AI price (₹5,000) → clamped to ₹390 with a notice; absurd low → floor
- [x] `ai_kept` true only when title and description are unedited; forged / foreign / missing token → not counted
- [x] A draft token is rejected as a login token (401)
- [x] The real SDK request (`/v1/responses`, `input_image` data URL, strict JSON schema) and parsing, via a mocked HTTP transport

## Proof
- `pytest`: **55 passed** (17 new), 9 s.
- Live HTTP on a fresh DB with no key:
  - "Cotton canvas, Mustard, 14 kg" → "Mustard cotton canvas off-cuts", ₹195/kg, in 2 ms
  - publishing it unchanged → `L-1042`, `aiKept: true`
- **Not verified against the real OpenAI API**: there's no key on this machine. Add `OPENAI_API_KEY` to `backend/.env` and post one lot to confirm (cost is one vision call per draft).

## Rollback
Revert the PR. No migration. Setting `OPENAI_API_KEY=` (empty) turns AI calls off without a code change.

## Follow-ups
- Phase 7 (web Post scrap) spreads the draft into the publish form and sends `aiDraftToken`.
- Phase 5 computes `aiKeptPercent` from `ai_kept` (source = "ai" only).
- Replace the placeholder reference prices with cited figures.
