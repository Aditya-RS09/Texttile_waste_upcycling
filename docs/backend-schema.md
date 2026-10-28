# Backend schema: Reweave (PRJ_53)

_Last updated: 2026-10-28 · claude-opus-5-5_

MySQL 8. Source of truth: `backend/app/models/`. Money is **integer paise**, timestamps are naive **UTC**, enum values match the React app. Columns marked _planned_ don't exist yet.

## Tables
### users
| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| id | int | no | auto | PK |
| role | enum(seller, buyer, admin) | no | | indexed |
| name, email (unique, lower-case), password_hash, phone, city | varchar | no | | |
| contact_person, state, business_type, gst, pickup_address | varchar/text | yes | | |
| interests | json (list of tags) | no | `[]` | buyer match preferences |
| verified | bool | no | false | set by an admin |
| created_at, updated_at | datetime | no | now | `joinedOn` = created_at date |
- Access: self read/write (not role or verified); admin can verify.

### listings / listing_photos / saved_listings
| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| id | int | no | auto | shown as `L-<id>` |
| seller_id | FK users | no | | indexed |
| title, description, fibre | varchar/text | no | | fibre indexed |
| weave, colour, swatch_hex, quality_note, gsm | varchar/int | yes | | |
| weight_kg | decimal(8,2) | no | | |
| weight_class / quality_grade | enum(Light, Medium, Heavy) / enum(A, B, C) | yes | | |
| price_per_kg_paise; price_min/max_paise | int | no / yes | | |
| tags, good_for, best_buyers | json | no | `[]` | |
| status | enum(draft, live, reserved, sold, withdrawn) | no | draft | indexed |
| reserved_until | datetime | yes | | 15-min payment hold |
| views, saves | int | no | 0 | |
| ai_raw (json), ai_kept (bool) | | yes | | the original AI draft; unedited? |
- `listing_photos(id, listing_id FK cascade, url, is_primary, created_at)`
- `saved_listings(user_id, listing_id)` composite PK, cascade
- Access: anyone logged in reads `live` lots; only the owner edits or withdraws, and only `draft`/`live` lots.

### orders / payments / order_events
| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| id | int | no | auto | shown as `ORD-<id>` |
| listing_id, buyer_id, seller_id | FK | no | | indexed |
| weight_kg, price_per_kg_paise | decimal / int | no | | copied at purchase |
| amount_paise, platform_fee_paise, payout_paise | int | no | | computed on the server, 5% fee |
| status | enum(placed, paid, picked_up, in_transit, delivered, cancelled, refunded) | no | placed | |
| payment_status / payout_status | enum(pending, paid, failed, refunded) / enum(pending, settled) | no | pending | |
| method | varchar(20) | yes | | UPI / Card / Netbanking / Simulated |
| placed_at, paid_at, picked_up_at, delivered_at, cancelled_at | datetime | mixed | | |
| in_transit_at, refunded_at | datetime | yes | | added in migration 0002 (Phase 4) |
| payout_settled_at | datetime | yes | | migration 0003; set by the simulated withdraw |
- `payments(id, order_id, razorpay_order_id unique, razorpay_payment_id unique, razorpay_signature, amount_paise, status, method, raw_event json, razorpay_refund_id)`; `razorpay_refund_id` added in 0002
- `order_events(id, order_id, status, note, actor_id, created_at)`: the timeline and audit trail
- Access: the buyer and the seller of an order read it (strangers get 404); admins read all. Status moves follow `services/order_rules.py`:
  - buyer or admin: `placed→cancelled`
  - seller or admin: `paid→picked_up`
  - admin only: `→in_transit→delivered`, `paid→refunded`, refund-needed `cancelled→refunded`
  - server only: `paid` (verified payment), `cancelled` (expired hold)
- Contact details (phone, email, pickup address) go to the other party only while the order is paid/picked_up/in_transit/delivered.

### impact_records
- `id, order_id (unique), seller_id, buyer_id, kg_diverted, co2_avoided_kg, seller_earned_paise, buyer_saved_paise, created_at`
- Written by the server only, exactly once, when an order is delivered (`services/impact.py`, called from `fulfilment.move`). The seed back-fills its delivered orders.
- CO₂ / ₹ saved are 0 while the fibre's reference factor is the 0 placeholder; dashboards show `null` ("not available") for those.

### notifications
- `id, user_id, kind, icon, text, meta, tone, is_read, created_at`, index `(user_id, is_read)`. Each user sees only their own.

### reference_prices
- `fibre (PK), base_scrap_price_per_kg_paise, new_fabric_price_per_kg_paise, co2_factor_kg_per_kg, source`
- Seeded with **placeholders marked "TBD source"** until Aditya supplies citations. Used by pricing guardrails, "% saved" and CO₂.

### match_feedback (migration 0003)
- `user_id, listing_id` (composite PK, cascade), `useful bool`, `created_at`. A buyer's 👍/👎 on a matched lot; changing your mind overwrites it. Backs `matchAccuracy`.

### _planned_ tables
- `password_resets(id, user_id, token_hash, expires_at, used_at)`, Phase 10, dev-mode forgot password

## Relationships
```mermaid
erDiagram
  USERS ||--o{ LISTINGS : sells
  LISTINGS ||--o{ LISTING_PHOTOS : has
  USERS ||--o{ SAVED_LISTINGS : saves
  LISTINGS ||--o{ SAVED_LISTINGS : "saved in"
  LISTINGS ||--o{ ORDERS : "bought via"
  USERS ||--o{ ORDERS : "buys / sells"
  ORDERS ||--o{ PAYMENTS : "paid by"
  ORDERS ||--o{ ORDER_EVENTS : timeline
  ORDERS ||--|| IMPACT_RECORDS : "delivered ->"
  USERS ||--o{ NOTIFICATIONS : receives
```

## Migrations
- Change a model → `alembic revision --autogenerate -m "…"` → read and fix the file → `alembic upgrade head` → run pytest. `alembic check` must say "No new upgrade operations".
- Never edit a migration that's already merged; add a new one.
- Rollback: `alembic downgrade -1`. Every migration must have a working `downgrade()`.
- Before the demo, run all migrations once on real MySQL (Homebrew or Railway).
