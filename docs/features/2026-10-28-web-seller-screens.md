# Feature: web seller screens (Phase 7)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
A garment unit can do its whole job on the website: post scrap from one photo with an AI draft, see and filter its lots, edit them, publish drafts and withdraw lots. Every button on these screens calls the real API.

## Approach
- **Shared helpers** that Phases 8–10 reuse:
  - `src/lib/format.js` (₹ with Indian grouping, "₹1.86 L", kg, dates, "2 h ago", countdown; `null` → "—")
  - `src/lib/labels.js` (status → word + badge tone, order-action wording, fibre/grade lists)
  - `src/hooks/useApi.js` (load + loading/error + reload; ignores stale answers)
  - `Modal` (native `<dialog>`: focus trap, Esc), `ConfirmDialog`, `Pager`, `TagInput`, `PhotoField`, `ListingForm` (+ `listingFields`, `listingBody`, `validateListing`)
- **Post scrap** (`/seller/post`) uses the same three API calls as the Flutter app: upload → describe → publish with `aiDraftToken`.
  - The fallback notice and the "price was brought into range" notice come straight from the API.
  - A stopwatch starts when the page opens, and the toast says "L-1042 is live · posted in 27 s".
  - The draft is kept in `sessionStorage`, so clicking away or refreshing doesn't lose it, and the browser asks before closing the tab mid-way.
- **My listings** (`/seller/listings`): status tabs, search and page all live in the URL. The buttons depend on the lot's state (draft: Edit / Publish / Withdraw; live: Edit / Withdraw; otherwise none), mirroring the API's `EDITABLE_STATUSES`. Withdrawing asks for confirmation first.
- **Edit** (`/seller/listings/:id/edit`): the same form, prefilled. It sends only the fields that changed, and can replace the photo. A sold or reserved lot opens read-only with the reason.
- **Backend:** `GET /listings/mine?q=` uses the same every-word search as browse, via the new `_match_words()` helper shared by both. It's additive (an extra optional parameter).
- **Dashboard:** the hero buttons, "View all" and "My recent listings" (with Edit) now use these pages and `/listings/mine`. The rest of the dashboard numbers go live in Phase 9.

## Changes
| File | What changed |
|---|---|
| `flow/src/lib/format.js`, `lib/labels.js`, `hooks/useApi.js` | new shared helpers |
| `flow/src/components/Modal.jsx`, `ConfirmDialog.jsx`, `Pager.jsx`, `TagInput.jsx`, `PhotoField.jsx`, `ListingForm.jsx` | new components |
| `flow/src/components/ListingCard.jsx` | real photo over the swatch, lot code, link, optional factory line, ₹ formatting |
| `flow/src/pages/SellerPost.jsx`, `SellerListings.jsx`, `SellerListingEdit.jsx` | new pages |
| `flow/src/App.jsx`, `components/DashboardLayout.jsx` | routes + the Post scrap and My listings menu items; only the role home uses `end` matching |
| `flow/src/pages/SellerDashboard.jsx` | buttons link to the new pages; recent listings from the API |
| `flow/src/styles/global.css` | new section "8b. APP PAGES" + responsive rules; `.dash-split > * { min-width: 0 }` (the Phase 6 overflow fix); top-bar buttons stay right on phones |
| `backend/app/routers/listings.py`, `backend/tests/test_listings.py` | `q` on `/listings/mine` + `test_my_listings_search` |

## Test checklist
- [x] `pytest`: **132 passed** (1 new)
- [x] `vite build` passes
- [x] playwright-cli, Chrome, against a freshly seeded API (no OpenAI key):
  - [x] Generate with nothing filled → "Enter the weight in kg." and "Pick the fibre."
  - [x] photo + 18.5 kg + Denim + indigo → the starter draft with the "AI is switched off…" notice, price ₹240, total ₹4,440
  - [x] Publish → `/seller/listings`, toast **"L-1042 is live · posted in 27 s"** (29 s by the wall clock from opening the page), draft storage cleared
  - [x] Edit the price to ₹225 → saved; the API shows 225 and `aiKept` still true (title and description untouched)
  - [x] Withdraw → the dialog has focus on "Keep it", Esc closes it; confirm → "Withdrawn" badge, listed under the Withdrawn tab
  - [x] `?q=poplin` → 1 lot; Drafts tab empty state
  - [x] `/seller/listings/1038/edit` (sold) → "This lot is sold, so it can't be changed any more.", form disabled, no Save
  - [x] At 360 px: generate a draft, edit the title, leave (the browser warns), come back → draft restored → Save as draft → Drafts tab → Publish → **L-1043 live**, `aiKept` false (title edited)
  - [x] No horizontal scroll at 360 px on Post, My listings and the dashboard
- [ ] Not checked: a real OpenAI draft (no key); keyboard-only posting (Phase 10's accessibility pass)

## Rollback
Revert the PR. The backend change is one optional query parameter, with no migration.
