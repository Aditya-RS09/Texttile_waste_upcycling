# Feature: web buyer screens + checkout (Phase 8)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
A buyer can find fabric (browse, filter, search, matched lots), look at one lot properly, save it for later, and buy it, with the payment confirmed by the server, never by the browser.

## Approach
- **Browse** (`/buyer/browse`): fibre, fabric weight, grade, sort and search all live in the URL (`?fibre=Cotton&sort=price_desc&q=poplin`), so refresh, back/forward and the top-bar search (Phase 10) just work. A "N filters on · Clear filters" line, and an empty state that offers to clear them.
- **Listing detail** (`/buyer/listings/:id`): photo (or the swatch with a note for seeded demo lots), price for the whole lot, ♡ save, facts table, good-for and tags, and a factory card that says contacts are shared after payment.
- **Checkout** (`components/Checkout.jsx`, a `useCheckout()` hook):
  - `POST /orders`: the server reserves the lot for 15 min, computes the amount itself, and says the **mode**
  - `razorpay` mode: Checkout.js is loaded only now (`lib/loadScript.js`) → Razorpay's own window → `POST /payments/verify` (signature checked on the server). Our dialog closes first, because a native `<dialog>` would sit above Razorpay's window.
  - `simulated` mode: our dialog says plainly that no money moves and why, then `POST /payments/simulate`; "Try the failed-payment path instead" demonstrates a failure.
  - A live countdown of the hold. **Not now** leaves the order unpaid and says how long the hold lasts. A reserved lot offers "Was that you? Resume your payment" (the API re-opens your own unpaid order, or answers 409 if it isn't yours). **Cancel order** releases the lot.
  - 409 "Someone else just bought or is buying this lot." → toast + the page re-reads the lot.
- **Saved lots** (`/buyer/saved`): every saved lot, sold ones marked; un-saving removes the card.
- **Dashboard:** "Matched for you" now comes from `GET /listings/matched` (`components/MatchedLots.jsx`), showing the score, the reasons, and 👍/👎 → `POST /listings/{id}/match-feedback`. This is the data behind the PPT's "% of matches rated useful". The hero buttons link to Browse and Saved. The KPI tiles, orders and activity go live in Phase 9.

## Changes
| File | What changed |
|---|---|
| `flow/src/pages/BuyerBrowse.jsx`, `ListingDetail.jsx`, `BuyerSaved.jsx` | new pages |
| `flow/src/components/Checkout.jsx`, `SaveButton.jsx`, `MatchedLots.jsx`; `lib/loadScript.js` | new |
| `flow/src/pages/BuyerDashboard.jsx` | matched lots from the API; hero buttons link |
| `flow/src/App.jsx`, `components/DashboardLayout.jsx` | routes + the Browse fabric and Saved lots menu items |
| `flow/src/styles/global.css` | buyer-page styles (filters, ♡, detail, facts, checkout, match rating) + responsive rules |

## Test checklist
- [x] `vite build` passes (no backend change in this phase)
- [x] playwright-cli, Chrome, against the seeded API (simulated payments):
  - [x] Dashboard "Matched for you": "Based on cotton · canvas · denim · medium weight", "40% match · cotton, bag makers"; 👍 → pressed + toast
  - [x] Browse: all → 6 lots; Fibre Cotton + Sort price high→low → `?fibre=Cotton&sort=price_desc`; + search "poplin" (Enter) → 1 lot, "2 filters on"; + Grade A → "No lots match these filters"; Clear → `?sort=price_desc`, 6 lots; Back → the previous filters return
  - [x] Detail L-1043: ₹2,460; Save → pressed, saves 1
  - [x] Buy → dialog "Pay for L-1043", ₹2,460, countdown 14:57, focus on Pay; the failed path → the error notice; Pay → "ORD-2292 is paid: ₹2,460 · sim_pay_…"; afterwards the lot shows **Sold** and no Buy button
  - [x] L-1041: Buy → Not now → toast "ORD-2293 is not paid yet… held for you for 14:57"; reload → Reserved + "Was that you? Resume your payment" → the dialog re-opens → Cancel order → "back on sale", Live
  - [x] Race: another buyer reserves L-1041 through the API while this page shows it live → Buy → toast "Someone else just bought or is buying this lot." and the page now says Reserved; no dialog
  - [x] 360 px: Browse, Detail, Saved and the dashboard have no horizontal scroll; the checkout dialog is 324 px wide
- [ ] Not checked: the real Razorpay window (needs test keys); "View order" in the paid dialog goes to `/buyer/orders/:id`, which Phase 9 adds (until then the unknown-route rule sends you to the dashboard)

## Rollback
Revert the PR (frontend only).
