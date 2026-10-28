# App flow: Reweave (PRJ_53)

_Last updated: 2026-10-28 · claude-opus-5-5_

## Screens (web routes)
- **Public:** `/login`, `/signup` (2 steps), `/forgot-password` (dev-mode reset)
- **Seller:**
  - `/seller`: dashboard
  - `/seller/post`: post scrap
  - `/seller/listings`, `/seller/listings/:id/edit`
  - `/seller/orders`, `/seller/orders/:id`
  - `/seller/earnings`, `/seller/impact`
- **Buyer:**
  - `/buyer`: dashboard
  - `/buyer/browse`, `/buyer/listings/:id` (detail; checkout opens here)
  - `/buyer/saved`
  - `/buyer/orders`, `/buyer/orders/:id`
  - `/buyer/payments`, `/buyer/impact`
- **Both roles:** `/settings` (profile, GST/pickup address, match preferences), the notifications dropdown in the top bar, and the top-bar search (seller: own lots and orders; buyer: opens Browse with `?q=`)
- **Admin:** `/admin` (overview), `/admin/units` (verify), `/admin/orders` (advance delivery, refund)
- **Mobile (Flutter, seller only):** Login → Home (my listings) → Post scrap (camera) → My orders
- Unknown URL → your own dashboard if logged in, else `/login`

## User journeys
### Sign up / log in
1. `/signup`: pick a side (seller/buyer) → details → `POST /auth/signup` → token saved → own dashboard.
2. `/login` → `POST /auth/login`. "Keep me logged in" decides localStorage vs sessionStorage.
3. On app start, `GET /auth/me` checks the saved token. A 401 anywhere → logged out → `/login`.

### Seller posts scrap (target < 60 s)
1. Dashboard "📷 Post new scrap" → `/seller/post`.
2. Take or upload a photo (`POST /uploads/photo`) and enter weight, fibre, colour.
3. "Generate listing" → `POST /ai/describe` returns title, description, tags, grade, price range, good-for and best buyers. The fallback draft is used if the AI fails.
4. The seller edits anything, then "Publish" → `POST /listings` (status `live`, `ai_kept` recorded).
5. Matching buyers are notified. Redirect to My listings with a success toast.

### Buyer finds and buys a lot
1. Dashboard "Matched for you" or `/buyer/browse` (filter fibre/weight/grade, sort, search, paginate).
2. Listing detail → ♡ save, or "Buy for ₹X".
3. `POST /orders` reserves the lot for 15 min and returns the Razorpay order (or a simulated one).
4. Razorpay Checkout (UPI/card) → `POST /payments/verify` checks the signature on the server → order `paid`, lot `sold`.
5. Success screen → order detail with its timeline. The seller gets a "payment received" notification.

### Fulfilment (simulated logistics)
1. Seller: Orders → "Mark picked up" on a paid order.
2. Admin: `/admin/orders` → "In transit" → "Delivered".
3. On delivery, the server writes exactly one impact record and notifies both sides. The payout becomes withdrawable.

### Money and impact
- Seller Earnings: pending vs settled payouts → "Withdraw to bank" (simulated) → all settled. "Download report" saves a CSV.
- Impact pages (both roles): kg diverted, CO₂ avoided, ₹ earned/saved, from impact records only.

### Admin verifies a unit
`/admin/units` → open a unit → check GST and pickup address → "Verify". The unit's "Verified" badge appears everywhere.

Edge cases:
- **Lot taken while you look:** "Buy" returns 409, so the page shows "Someone just bought this" and refreshes.
- **Payment closed or failed:** the order stays `placed`; Retry pay works until the reservation expires, after which the lot goes back to `live` and the order is `cancelled`.
- **Tampered callback:** 400 and the order stays `placed`.
- **AI timeout:** the fallback draft appears with a notice.
- **Empty states:** no listings, no orders, no matches; each offers a next step.
- **Errors:** offline or 500 shows a banner with Retry. Upload > 5 MB or a non-image shows an inline error.
- **Wrong role:** sent to your own dashboard (the API returns 403).

## Navigation map
```mermaid
flowchart LR
  Login --> SellerDash & BuyerDash & Admin
  Signup --> SellerDash & BuyerDash
  SellerDash --> Post --> MyListings --> EditListing
  SellerDash --> SOrders --> SOrderDetail
  SellerDash --> Earnings & SImpact & Settings
  BuyerDash --> Browse --> Detail --> Checkout --> BOrderDetail
  BuyerDash --> Saved --> Detail
  BuyerDash --> BOrders --> BOrderDetail
  BuyerDash --> Payments & BImpact & Settings
  Admin --> Units & AOrders
```
