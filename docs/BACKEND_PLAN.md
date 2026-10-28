# Reweave backend plan (FastAPI + MySQL)

A working checklist for the backend of PRJ_53. `[x]` = done in the scaffold, `[ ]` = still to build.
Run instructions are in [`backend/README.md`](../backend/README.md).

> **Since 2026-10-28** the schedule and phase breakdown live in [`implementation-plan.md`](implementation-plan.md) (Phases 1–5 cover this backend). This file stays as the endpoint and logic reference.

## 1. The contract: match the frontend's fake data

The files in `flow/src/data/` are the API contract. The backend returns **camelCase JSON** (Pydantic `alias_generator=to_camel`) with the same field names and enum values, so the React app changes as little as possible.

| Frontend source | Backend must provide |
|---|---|
| `context/AuthContext.jsx` | signup / login / me with JWT; user fields `id, name, email, role, city, phone, businessType, verified, joinedOn, interests` |
| `data/listings.js` | listing CRUD, photo upload, browse with `FIBRE/WEIGHT/GRADE/SORT_OPTIONS`, nested `factory {id, name, city}` |
| `data/orders.js` | order status `placed, paid, picked_up, in_transit, delivered, cancelled, refunded`; payment `pending, paid, failed, refunded`; `amount, platformFee (5%), payout, method, razorpayId` |
| `data/dashboard.js` | `SELLER_SUMMARY`, `BUYER_SUMMARY`, charts `[{label, value}]`, activity `[{icon, text, meta, time, tone}]`, all computed from real rows |
| `pages/Login.jsx` proof numbers | public stats: kg saved, ₹ earned by factories, live listings |
| `components/ListingCard.jsx` | listing status `draft, live, reserved, sold` (+ `withdrawn`) |
| PPT slide 13 | AI: photo + weight + fibre + colour → title, description, tags, grade, price range, good-for, best buyers |
| PPT slide 15 | 0 false PAID (incl. tampered callback) · 1 impact record per delivered order · 85% AI kept · < 2 s loads |
| PPT slide 12 | OpenAI / Razorpay / DB secrets live only on the server |

**Money is stored as integer paise** (`*_paise` columns), since Razorpay works in paise. Convert to rupees in the response schemas.

## 2. Database (all tables exist in `backend/app/models/`)

| Table | Purpose |
|---|---|
| `users` | role `seller / buyer / admin`, profile, GST, pickup address, `interests` JSON, `verified` |
| `listings` | one scrap lot; AI fields; `status`, `reserved_until`, `views`, `saves`, `ai_raw` (original AI output), `ai_kept` |
| `listing_photos` | photo URLs per listing, one `is_primary` |
| `saved_listings` | buyer ♡ saves (composite PK) |
| `orders` | whole-lot purchase; amount / fee / payout in paise; `status`, `payment_status`, `payout_status`, timestamps per step |
| `payments` | Razorpay `order_id`, `payment_id`, signature, raw webhook event |
| `order_events` | timeline/audit of every status change, which feeds "Recent activity" |
| `impact_records` | **one per delivered order** (`order_id` UNIQUE): kg diverted, CO₂ avoided, ₹ earned, ₹ saved |
| `notifications` | the bell + activity feed |
| `reference_prices` | per fibre: base scrap price, new-fabric price, CO₂ factor (**cite a source** for these numbers) |

## 3. Endpoints

### Auth / users
- [x] `POST /api/auth/signup` → `{token, user}` (role `seller` or `buyer` only; admins are seeded)
- [x] `POST /api/auth/login` → `{token, user}`
- [x] `GET /api/auth/me`
- [x] `PATCH /api/users/me`: GST, pickup address, interests
- [x] profile score (0–100) computed from filled fields → `profileScore`

### Listings
- [x] `POST /api/uploads/photo` → `{photoUrl}`: check type/size (≤ 5 MB), re-encode with Pillow, save via a `storage.save()` interface (local `uploads/` in dev, Cloudinary/S3 in prod)
- [x] `POST /api/ai/describe` → AI draft (see §4.5); publish records `ai_kept` via the signed `aiDraftToken`
- [x] `POST /api/listings`: publish a draft (`ai_kept` and buyer notifications come in Phases 2 and 5)
- [x] `GET /api/listings?fibre=&weightClass=&grade=&sort=&q=&page=`: browse (`live` only)
- [x] `GET /api/listings/{id}`: detail, `views += 1`
- [x] `PATCH /api/listings/{id}`, `DELETE /api/listings/{id}` (→ `withdrawn`): owner only
- [x] `GET /api/listings/mine` (seller); [x] `GET /api/listings/matched` (buyer) + `POST /api/listings/{id}/match-feedback`
- [x] `POST|DELETE /api/listings/{id}/save`, `GET /api/saved`

### Orders / payments
- [x] `POST /api/orders {listingId}`: reserve the lot, compute the amount **server-side**, create the Razorpay order → `{orderId, razorpayOrderId, amount, keyId}`
- [x] `POST /api/payments/verify`: check the signature, then mark the order paid
- [x] `POST /api/payments/webhook`: Razorpay webhook (source of truth, idempotent)
- [x] `GET /api/orders`: the caller's orders (as buyer or as seller)
- [x] `PATCH /api/orders/{id}/status`: state machine
- [x] `POST /api/seller/withdraw`: simulated settlement (`payout_status → settled`)

### Dashboards / misc
- [x] `GET /api/seller/summary | chart | activity`
- [x] `GET /api/buyer/summary | chart | activity`
- [x] `GET /api/public/stats` (Login page numbers)
- [x] `GET /api/notifications`, `POST /api/notifications/read`
- [x] `PATCH /api/admin/users/{id}/verify`, admins move orders with `PATCH /api/orders/{id}/status` (simulated delivery partner); `GET /api/admin/units`

## 4. Logic to get right

1. **No double-selling.** Reserve atomically:
   ```sql
   UPDATE listings SET status='reserved', reserved_until=NOW() + INTERVAL 15 MINUTE
   WHERE id=:id AND status='live';
   ```
   Continue only if `rowcount == 1`. Put expired reservations back to `live` (lazily on read, or with a small periodic task in the FastAPI lifespan).
2. **Payment truth (0 false PAID).** Never trust the client.
   - `/payments/verify`: HMAC-SHA256 of `razorpay_order_id|razorpay_payment_id` with the **key secret** (`client.utility.verify_payment_signature`). Also check that the amount matches the DB. Make the update idempotent.
   - `/payments/webhook`: verify `X-Razorpay-Signature` over the **raw request body** with the **webhook secret**, and ignore events you've already processed.
   - A wrong signature returns 400, and the order stays `placed`. Write a test for exactly this; it's a PPT KPI.
   - For local webhook testing, expose port 8000 with ngrok or cloudflared.
3. **Order state machine.**
   ```
   placed → paid → picked_up → in_transit → delivered
   placed → cancelled          paid → refunded
   ```
   The seller may set `picked_up`; admin/simulation sets `in_transit` and `delivered`. Reject every other transition. Each move writes an `order_events` row and a notification.
4. **Impact.** On `delivered`, insert exactly one `impact_records` row:
   - kg = order weight
   - CO₂ = kg × fibre factor
   - ₹ saved = (new-fabric price − paid price) × kg
   - seller earned = payout
5. **AI module (`services/ai_service.py`).**
   - Resize the photo to ≤ 1024 px, then call an OpenAI vision model with **structured JSON output** and validate it with a Pydantic schema.
   - Clamp the price with `services/pricing.py` (base price for the fibre × grade multiplier, ± a band). The model suggests; the rules decide.
   - On timeout or error, fall back to a rule-based draft so posting never blocks.
   - Store the raw output in `ai_raw`. On publish, `ai_kept = title and description unchanged`, which gives "AI descriptions kept" its numbers.
   - Compute `swatch_hex` as the dominant colour of the photo (Pillow).
6. **Matching (`services/matching.py`).** score = 0.6 × tag overlap with buyer interests + 0.25 × (buyer business type in `bestBuyers`) + 0.15 × same state. On publish, notify buyers above a threshold.
7. **Dashboards are SQL aggregates.**
   - `pendingPayout` = Σ payout where paid and not settled
   - `ordersToPack` = count of paid and not picked up
   - `aiKeptPercent` = kept ÷ total
   - charts = `GROUP BY` month over the last 6 months
8. **Security.**
   - Check role **and ownership** on every route.
   - Allowlist origins for CORS.
   - Keep secrets only in `.env`.
   - Reveal phone numbers and addresses only after payment.
   - Rate-limit login if time allows.

## 5. Timeline (R4 viva ≈ 13 Nov)

_Superseded by [`implementation-plan.md`](implementation-plan.md); kept for history._

**Week 1 (Oct 18–24): unblock the frontend**
- [x] Scaffold: config, DB session, CORS, `/api/health`, docker-compose for MySQL
- [x] All models + initial Alembic migration
- [x] Seed script (demo accounts, 10 lots, 6 orders) with the seller-name mismatch fixed
- [x] Auth: signup / login / me / `require_role` + tests
- [ ] Photo upload + listings CRUD + browse/filter/sort + saved lots
- [ ] Send Aditya the `/docs` link + the wiring steps (axios client, Vite proxy, AuthContext)

**Week 2 (Oct 25–31): the two hard features**
- [ ] AI describe + pricing guardrails + fallback + `ai_raw` / `ai_kept`
- [ ] Orders + reservation + Razorpay order + verify + webhook + tampered-signature test

**Week 3 (Nov 1–7): close the loop**
- [ ] State machine + simulated logistics + `order_events`
- [ ] Impact records + `reference_prices` + summary/chart/activity endpoints + public stats
- [x] Matching + notifications + profile score + simulated withdraw

**Week 4 (Nov 8–12): harden and ship**
- [ ] Full pytest suite (below) + Postman collection for the viva
- [ ] Deploy: FastAPI on Render/Railway, managed MySQL, photos on Cloudinary/S3, HTTPS, env vars; frontend on Vercel/Netlify with `VITE_API_URL`
- [ ] Buffer for React/Flutter integration bugs

## 6. Tests to have before the viva
- [x] signup / login / wrong password / duplicate email / role guard / tampered JWT
- [ ] a seller can't edit another seller's listing; a buyer sees only their own orders
- [ ] two concurrent buys of one lot → exactly one succeeds
- [ ] valid Razorpay signature → paid; tampered → 400 and still `placed`; webhook replay is a no-op
- [ ] illegal status jumps rejected
- [ ] delivering an order creates exactly one impact record
- [ ] AI endpoint falls back when OpenAI is mocked to fail
