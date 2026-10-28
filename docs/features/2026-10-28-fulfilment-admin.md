# Feature: Fulfilment, admin, notifications (Phase 4)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
- Paid orders move to delivered under clear rules, and everyone hears about each step.
- Buyer and seller get each other's contact details once money has changed hands.
- Admins verify units, run the (simulated) delivery partner and issue refunds.

## Approach
- **State machine as data** (`services/order_rules.py`): `(from, to) → roles`.

  | Move | Who may make it |
  |---|---|
  | placed→cancelled | buyer, admin |
  | paid→picked_up | seller, admin |
  | picked_up→in_transit, in_transit→delivered | admin |
  | paid→refunded, "refund needed" cancelled→refunded | admin |

  - Illegal move → 409. Wrong role, or not this order's buyer/seller → 403. A stranger → 404 (they can't see the order).
  - `paid` is never set here; only a verified payment does that.
- **`allowedActions` on every order**, computed for the viewer. The web app shows exactly these buttons, so no button ever fails.
- **`services/fulfilment.py` → `move()`:**
  1. The refund call to the gateway happens first; on failure → 502 and nothing changes.
  2. Then the timestamp, the side effects, one event, the notifications, and one commit.
  - Cancel/refund-before-pickup puts the lot back on sale. A "refund needed" refund leaves the lot with its new owner.
- **Refunds:** Razorpay `payment.refund(id, {amount, speed: normal, receipt})` when keyed. Simulated payments get `sim_rfnd_…`. The refund id is stored on the payment.
- **Contact reveal:** phone, email and the factory's pickup address are shown to the other party only while the order is paid / picked up / in transit / delivered; admins always see them.
- **Notifications** (`services/notifications.py`): written in the same transaction as the change they describe. Recipients:
  - a new order → the seller
  - paid → both sides
  - a failed attempt → the buyer
  - an expired hold → both sides
  - "refund needed" → the buyer + every admin
  - each delivery step → the other side
  - a refund → both sides
  - verify / unverify → the user
- **Admin:** `GET /api/admin/units` (unverified first; GST, pickup address, `readyToVerify`, listing/sold counts), `PATCH /api/admin/users/{id}/verify`.
- **Migration `0002`:** `orders.in_transit_at`, `orders.refunded_at`, `payments.razorpay_refund_id`.

## Changes
| File | What changed |
|---|---|
| `backend/alembic/versions/0002_order_fulfilment_timestamps.py` | new migration (upgrade + downgrade) |
| `backend/app/models/order.py` | 3 new columns |
| `backend/app/services/order_rules.py` | new: transitions, `check_move`, `allowed_actions`, `contacts_visible`, `needs_refund` |
| `backend/app/services/fulfilment.py` | new: `move()`, gateway refund, relisting, step notifications |
| `backend/app/services/notifications.py` | new: `notify`, `notify_admins`, ₹ formatting with Indian grouping |
| `backend/app/services/orders.py` | notifications on placed / paid / failed / expired / refund-needed; viewer-aware `to_order_out` (contacts, `needsRefund`, `allowedActions`) |
| `backend/app/services/payments.py` | `refund_payment()`; clearer gateway error text |
| `backend/app/schemas/order.py` | `PartyOut` contact fields, `needsRefund`, `allowedActions`, `StatusChangeIn` |
| `backend/app/routers/orders.py` | `PATCH /api/orders/{id}/status` |
| `backend/app/routers/notifications.py`, `admin.py` | new |
| `backend/tests/test_fulfilment.py`, `test_notifications.py`, `test_admin.py` | 29 new tests |

## Test checklist
- [x] Full journey placed → paid → picked_up → in_transit → delivered: events, notifications, `allowedActions` at each stage
- [x] Illegal jumps → 409 (5 from paid, unpaid pickup, undoing delivered); wrong person → 403; strangers → 404
- [x] Buyer cancels before paying → lot live, seller told
- [x] Admin refund (simulated) → refunded, lot live, both told; the Razorpay refund is called with (payment id, amount, receipt); a gateway failure → 502 with nothing changed
- [x] "Refund needed" after a late payment → admins told, refund leaves the lot with the winner; nothing to refund on a never-paid order → 409
- [x] Contacts hidden before payment, shown after, hidden again after a refund; admins always see them
- [x] Notifications: only your own, unread count, mark by id (others' ids ignored) and mark all, Indian ₹ grouping
- [x] Admin units list + verify/unverify with notifications; admin-only; can't verify admins
- [x] Migration: upgrade, downgrade (columns gone), upgrade again; `alembic check` clean; MySQL DDL rendered

## Proof
- `pytest`: **110 passed** (29 new), 19 s.
- Live HTTP on a fresh DB migrated 0001 → 0002:
  - the phone is hidden before payment and shown after
  - `allowedActions` per viewer: buyer `[]`, seller `[picked_up]`, admin `[picked_up, refunded]`
  - a buyer's pickup → 403; paid→delivered → 409
  - the seller / admin moves reach `delivered`
  - both inboxes show the full story with ₹ formatting
  - admin units list counts are correct
- Not run against real MySQL or real Razorpay refunds (same open items as Phase 3).

## Rollback
- `alembic downgrade 0001`, then revert this PR. The new columns are nullable and unused by older code, so reverting the code alone is also safe.

## Follow-ups
- Phase 5: write the impact record inside `move(... delivered)`; withdraw settles delivered payouts.
- Phase 10: the web admin pages (units, delivery board, refunds), the 🔔 dropdown, and order buttons from `allowedActions`.
