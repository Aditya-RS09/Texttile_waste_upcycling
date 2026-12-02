# Feature: shell, settings, admin, polish (Phase 10)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
No dead controls and no fake data anywhere: a working 🔔 and search, a Settings page that feeds verification and matching, the admin's whole job in the UI, an honest "forgot password", and every page checked at phone, tablet and desktop widths.

## Approach
- **🔔** (`NotificationBell`): unread count (shown outside the glass button, which clips its children), a list with "x min ago", click to mark one read, "Mark all read". Refreshes on every page change and every 60 s while the tab is visible. Esc / an outside click closes it, and focus returns to the bell.
- **Top-bar search** goes to the page that can search for this role: buyer → Browse `?q=`, seller → My listings `?q=` (which also has its own search box, because the top bar hides search on phones), admin → Units `?q=`.
- **Settings** (`/seller/settings`, `/buyer/settings`, reached from the sidebar or the avatar):
  - profile, state (with suggestions); for sellers, GST (same GSTIN rule as the API) + pickup address; interests with one-tap suggestions
  - saves only what changed via `PATCH /users/me`, then updates AuthContext, so "Profile strength" changes everywhere at once
  - the dashboard's "Match preferences" opens `#interests`
- **Admin:**
  - Overview: live platform numbers + a to-do list (units ready to verify, picked up → in transit, in transit → delivered, refunds needed), each linking to the filtered page
  - Units: tabs and search, a card per unit with what's needed to verify it, Verify / Remove badge (with a confirmation)
  - Orders: the same `OrdersPage` / `OrderDetail` as the other roles, with `role="admin"`; the admin's buttons come from `allowedActions`
- **Forgot password:** a help page, plus `backend/scripts/reset_password.py` for the admin (see `decisions.md`).
- **Clean-up:** `src/data/` deleted (the demo-login chips moved to `src/demoAccounts.js`); the sidebar's "soon" mechanism removed (every item is real); `flow/README.md` rewritten for the API-backed app.
- **Accessibility:**
  - a "Skip to content" link
  - every menu link has its full name for screen readers
  - phone tabs use short labels ("Browse", "Saved") so 6 fit in 360 px
  - Settings stays out of the phone tab bar and is reached from the avatar
- `AdminHome` pluralises "1 paid order".

## Changes
| File | What changed |
|---|---|
| `flow/src/components/NotificationBell.jsx` | new |
| `flow/src/components/DashboardLayout.jsx` | search, bell, avatar → settings, admin menu, Settings item, short phone labels, skip link; "soon" removed |
| `flow/src/pages/Settings.jsx`, `AdminUnits.jsx`, `ForgotPassword.jsx` | new |
| `flow/src/pages/AdminHome.jsx` | rewritten: live counts + to-do |
| `flow/src/pages/SellerListings.jsx` | in-page search box |
| `flow/src/pages/Login.jsx`, `src/demoAccounts.js`; `src/data/` | "Forgot password?" link; demo hints moved; fake data deleted |
| `flow/src/App.jsx`, `styles/global.css`, `flow/README.md` | routes; bell/settings/admin/skip-link styles; README |
| `backend/scripts/reset_password.py`, `backend/tests/test_auth.py` | admin CLI reset + test |

## Test checklist
- [x] `pytest`: **135 passed** (1 new); `vite build` passes; `grep` finds no `src/data` imports (the folder is gone)
- [x] playwright-cli, Chrome:
  - [x] Admin overview to-do counts; a freshly signed-up seller with GST + address shows **Ready to verify** → Verify → "is now a verified unit", the unit gets a notification; search "erode" finds it; Remove badge (confirm) → back to Ready to verify
  - [x] Admin orders: Picked up tab → ORD-2280 (both parties' contacts shown) → Mark in transit → Mark delivered (each confirmed) → timeline "In transit > Delivered"; ORD-2296 (paid) → **Refund buyer** (confirm) → Refunded, and L-1041 is live again (refunded before pickup)
  - [x] Seller 🔔: "Notifications, 14 unread" → 12 items → click one → 13 → Mark all read → no badge; Esc closes it and focus returns to the bell
  - [x] Seller top search "denim" → `/seller/listings?q=denim` → 2 lots; buyer top search "silk" → `/buyer/browse?q=silk`, filled into the search box
  - [x] Seller settings: a bad GSTIN → inline error; GST + pickup address → "Profile saved · 100% complete"; the dashboard says "Your profile is complete."
  - [x] Buyer: Match preferences → `/buyer/settings#interests` → "+ linen" → saved
  - [x] Forgot password? → help page → back to login
  - [x] Keyboard only: log in (Tab, type, Enter); the first Tab is "Skip to content" → focus lands in `main`; Tab to Post scrap → Enter on the photo button opens the file chooser → weight, fibre (typeahead), colour → Generate → Tab to Publish → **L-1044 is live · posted in 44 s**
  - [x] **Responsive matrix: 75 page × width combinations** (3 public + 22 logged-in pages × 360 / 768 / 1280) → **0 with horizontal scroll, 0 error states**; 44 screenshots saved
  - [x] At 360 px the buyer's 6 tabs read "Home | Browse | Saved | Orders | Payments | Impact"; their accessible names stay the full labels
- [ ] Not checked: screen-reader announcement order on a real screen reader (only the accessibility tree was checked)

## Rollback
Revert the PR. The backend addition is a CLI script and its test; no API or schema change.
