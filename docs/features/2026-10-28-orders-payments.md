# Feature: Orders + payments (Phase 3)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
A buyer can buy a whole lot safely:
- the lot is held while they pay
- only a verified payment marks the order paid (PPT slide 15: "0 false PAID, including a tampered callback")
- it all works with Razorpay test keys or, without keys, in a simulated mode for the demo

## Approach
- **Atomic reserve** (`services/orders.py` → `reserve_listing()`): one `UPDATE … SET status='reserved' WHERE id=? AND status='live'`; only `rowcount == 1` wins. The hold is 15 min (`RESERVATION_MINUTES`).
- **Server-side money:** the amount, the 5% fee and the payout come from `order_amounts()`; the browser never sends an amount.
- **Gateway** (`services/payments.py`): Razorpay `order.create` when both keys are set; otherwise `sim_order_…` ids. A Razorpay failure → 502 and the whole transaction (reservation + order) is rolled back.
- **Getting paid:**
  - `/payments/verify` checks the HMAC of `order_id|payment_id` with the key secret.
  - `/payments/webhook` checks the HMAC of the raw body with the webhook secret, plus the amount.
  - `/payments/simulate` returns **404 whenever keys are set**.
  - Every path goes through `mark_paid()`, which is idempotent: replaying the same payment changes nothing; a different payment on a paid order → 409.
- **Expiry:** `release_expired_reservations()` runs at the start of browse / detail / my listings / order reads. Expired holds → lot `live`, order `cancelled` (+ event).
- **Late payment:** if the lot is still free it's taken and the order is paid. If someone else bought it, the order stays cancelled with `payment = paid` and the event "refund needed" (the refund itself is Phase 4).
- **Resume:** pressing Buy again on your own unpaid order re-opens the same checkout (200, `resumed: true`).

## Changes
| File | What changed |
|---|---|
| `backend/app/services/payments.py` | new: Razorpay/simulated gateway, signature checks |
| `backend/app/services/orders.py` | new: reserve, place, mark paid/failed, expiry, role-scoped reads, output builders |
| `backend/app/schemas/order.py` | new: `OrderOut` (orders.js shape), `OrderDetailOut`, `CheckoutOut`, `VerifyIn`, `SimulateIn` |
| `backend/app/routers/orders.py` | new: `POST /api/orders`, `GET /api/orders`, `GET /api/orders/{id}` |
| `backend/app/routers/payments.py` | new: verify, webhook, simulate |
| `backend/app/routers/listings.py` | browse / mine / detail release expired holds first |
| `backend/app/core/config.py`, `.env.example` | `RESERVATION_MINUTES`, `razorpay_enabled` |
| `backend/tests/test_orders.py`, `test_payments.py` | 26 new tests |

## Test checklist
- [x] Two buyers race for one lot (two real DB sessions, threads) → exactly one wins; stable over repeated runs
- [x] Valid signature → paid; the same callback again → no change; a different payment → 409
- [x] Tampered signature / swapped payment id / wrong secret → 400, order still `placed`, lot still `reserved`
- [x] Webhook: paid once even when retried; bad signature 400; wrong amount not paid; `payment.failed` keeps the order open; off without a secret
- [x] Simulate route 404 when keys are set; simulate success, failure + retry, someone else's order 404
- [x] Expired hold → lot back on sale, order cancelled; late payment wins if free, needs a refund if not
- [x] `GET /orders` scoped to buyer / seller / admin; detail 404 for strangers; timeline order correct
- [x] The Razorpay `order.create` payload is pinned via a fake SDK client

## Proof
- `pytest`: **81 passed** (26 new), 14 s.
- Live HTTP, simulated mode:
  - buy L-998 → resume returns 200
  - a second buyer gets 409
  - simulate → `ORD-2292 paid`, lot `sold`
  - the seller sees the order with a ₹1,596 payout; another seller gets 404
  - the timeline shows placed → paid
- Live HTTP, Razorpay mode with fake keys:
  - the real call reached Razorpay ("Authentication failed")
  - the buyer got 502 and the lot stayed `live` (rolled back)
  - the simulate route returned 404
- **Not yet done with real Razorpay test keys**: needs your test-mode key id + secret, plus a public URL (tunnel or deploy) for the webhook.

## Rollback
Revert the PR (no migration). To stop all Razorpay calls without a deploy, empty `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET`; the app falls back to simulated payments.

## Follow-ups
- Phase 4: notifications on paid, the admin refund action for "refund needed" orders, and contact details revealed after payment.
- Phase 8: the web Checkout (Razorpay Checkout.js, or the simulated dialog with Pay / Fail buttons) and the 409 "just sold" message.
