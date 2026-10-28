# UI/UX brief: Reweave (PRJ_53)

_Last updated: 2026-10-28 · claude-opus-5-5_

## Feel
Warm, tactile, confident, factory-floor simple. Reference: the existing Reweave screens (dark "ink" + cream "paper" + crimson accent, Apple-style liquid-glass buttons).

## Users and context
- **Seller:** phone first (Flutter app or mobile web), on the factory floor, a few times a week, often with one hand busy.
- **Buyer:** laptop or desktop, browsing in sessions, comparing lots.
- **Admin:** desktop, short daily check-ins.

## Visual direction
- **Colors:** keep the tokens in `flow/src/styles/global.css` section 1 (`--ink`, `--paper`, `--red`, status `--ok / --warn / --bad`). No new colours without a token.
- **Typography:** Archivo (headings), Inter (body), as now.
- **Density and spacing:** the existing 4 px scale (`--s1…`), cards on paper, generous padding.
- **Light / dark mode:** light app with a dark sidebar and auth screens, as now. No dark-mode toggle in v1.
- **Component library:** none. Reuse `GlassButton`, `Badge`, `StatCard`, `ListingCard`, `BarChart`, and add new components in the same file and BEM style (`.block-element--modifier`).

## Behaviour rules (the "every button works" contract)
- Every button and link does something real. No "soon" labels and no dead buttons.
- Async buttons show progress ("Posting…") and are disabled while working.
- Destructive actions (withdraw a listing, cancel, refund) ask for confirmation.
- Every list has three states: **loading** (skeleton), **empty** (message + next-step button), **error** (message + Retry).
- Numbers come from the API, never hard-coded. If a number has no source yet, hide it.

## Responsive rules
- No horizontal page scroll down to **360 px** wide.
- Keep the existing breakpoints: 1000 px (sidebar collapses to icons) and 660 px (single column). Under 660 px the sidebar becomes a **bottom tab bar**.
- Tables turn into stacked cards under 660 px.
- Touch targets ≥ 44 px; forms are one column on phones.
- Check every page at 360, 768 and 1280 px.

## Key screens
| Screen | Purpose | Main actions |
|---|---|---|
| Seller dashboard | today's picture | post scrap, view listings, download report, withdraw |
| Post scrap | photo → AI draft → publish | upload/take photo, generate, edit fields, publish |
| My listings | manage lots | edit, withdraw, filter by status |
| Orders (seller) | fulfil | mark picked up, view timeline, buyer contact after payment |
| Earnings / Impact | money and impact | withdraw (simulated), CSV report |
| Buyer dashboard | matches + orders | browse, buy, match preferences |
| Browse + Listing detail | find and judge a lot | filter, sort, search, save, buy |
| Checkout | pay | Razorpay Checkout or simulated payment |
| Orders / Payments / Impact (buyer) | track | timeline, receipts |
| Settings | profile | complete profile, GST, pickup address, interests |
| Admin | operate | verify units, advance deliveries, refund |
| Mobile (Flutter) | seller on the go | log in, camera post, my listings, my orders |

## Accessibility
WCAG AA contrast, full keyboard navigation, `aria-label` on icon-only buttons (🔔, ⌕, ♡), visible focus ring, status badges that always include text, and form errors tied to their fields (`aria-describedby`).

## Don'ts
- No new UI framework (Tailwind, MUI, shadcn); stay with `global.css`.
- Don't change the design tokens or the liquid-glass look.
- No fake or placeholder numbers in the UI.
- No emoji-only controls without a text label or `aria-label`.
