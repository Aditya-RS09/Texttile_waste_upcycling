# Viva demo script (about 10 minutes)

_Written 2026-10-28 · claude-opus-5-5. Rehearse it twice before the viva (about 11–12 Nov)._

The goal: show the whole loop (post → match → buy → deliver → impact) with real data, and be able to say where every number comes from.

## Before the panel arrives (5 minutes)

```bash
cd backend && source .venv/bin/activate
python -m scripts.seed --reset             # a clean, known state: 18 lots, 6 orders
uvicorn app.main:app --reload              # keep this terminal visible: it shows each request
cd ../flow && npm run dev                  # http://localhost:3000
```

- Open **three browser windows** (or profiles): seller, buyer, admin, each logged in with its demo chip on the login page. Separate profiles keep the logins apart.
- Have a scrap photo ready on the desktop (`docs/postman/sample-scrap.jpg` works), or use the phone with the APK.
- Optional: the Flutter app in Chrome or on a phone, logged in as `factory@reweave.in`.
- Check `http://localhost:8000/docs` opens (the API docs, for questions).

**No Wi-Fi?** Everything runs on the laptop. Without an OpenAI key the draft comes from the rule-based fallback and says so; without Razorpay keys payments are simulated and the checkout says so. Both are designed behaviours, not errors.

For a hosted test-mode run, follow the [release handover](release-handover.md). Confirm capture in the Razorpay dashboard and in the order timeline. Keep the local simulated run available for rehearsal.

## The walk-through

| # | Window | Do this | Say this |
|---|---|---|---|
| 1 | Login page | Point at the three numbers | "These are live from `/api/public/stats`: delivered kilograms, money paid out to units, live lots. Nothing on any page is hard-coded." |
| 2 | Seller | Dashboard | "A garment unit's home. Every tile comes from its own orders and lots. A dash means 'no data yet', never an invented number." |
| 3 | Seller | **Post scrap** → add the photo → 12 kg, Denim, indigo → **Generate listing** | "One photo plus three inputs. The server resizes the photo, takes the main colour, and asks the AI for a draft. The price is clamped by our rules (reference price × grade), so the AI can't invent a crazy price." |
| 4 | Seller | Point at the notice, change one word in the title → **Publish lot** | "The draft is signed by the server. When it's published we compare, so 'AI descriptions kept as-is' is measured, not claimed." Read out the toast: **"posted in N s"** (target under 60 s). |
| 5 | Buyer | Dashboard → **Matched for you** → 👍 on a match | "Matching is a transparent score: 60% interests, 25% business type, 15% same state, and it shows the reasons. 👍/👎 is how we measure 'matches rated useful'." |
| 6 | Buyer | **Browse** → search "denim" → open the new lot → ♡ save → **Buy** | "Buying reserves the lot for 15 minutes with one atomic database update, so two buyers can never both get it. The amount is computed on the server, never sent by the browser." |
| 7 | Buyer | In Demo checkout, choose **Simulate decline**, then **Simulate payment**. Open the receipt to follow the order. In Razorpay test mode, wait for **Payment received**. | "Demo checkout uses the same reservation and order timeline. In Razorpay test mode, the server verifies capture before showing the receipt." |
| 8 | Seller | 🔔 shows the new order → Orders → open it → **Mark picked up** | "The buyer's phone appears only now that it's paid. The buttons come from the server's `allowedActions`, so the UI can't offer an illegal move." |
| 9 | Admin | Overview → **Picked up → mark in transit** → open the order → Mark in transit → Mark delivered | "The admin plays the delivery partner (simulated logistics, a deliberate scope decision). Delivering writes exactly one impact record." |
| 10 | Seller | **Earnings** → Withdraw → **Impact** | "The payout unlocks on delivery. The withdrawal is a simulated settlement (real payouts need RazorpayX and KYC). Impact is built only from impact records: one per delivered order." |
| 11 | Admin | **Units** → verify a unit | "GST and pickup address are checked before the Verified badge, which buyers see on every lot." |
| 12 | Phone (optional) | Flutter app: post a lot with the camera | "Same account, same API. It shows up on the website's My listings at once." |

## PPT slide 15 targets → where the proof is

| Target | Proof |
|---|---|
| 0 false PAID, incl. a tampered callback | `backend/tests/test_payments.py` (valid signature, tampered fields, webhook replay); Postman "TAMPERED payment signature is rejected (400)" |
| 1 impact record per delivered order | `test_one_impact_record_per_delivered_order`; Impact page "one per delivered order" |
| 85% of AI descriptions kept | Seller KPI "AI descriptions kept as-is", from signed drafts (counts real AI drafts only) |
| Post in under 60 s | the "posted in N s" toast (27–44 s in our runs) |
| Matches rated useful | the buyer hero line, from 👍/👎 |
| Same account on web and mobile | Step 12. Time a physical Android camera post and confirm it appears on the website. |
| < 2 s page loads | Record browser Network timings for Dashboard, Browse, and Listing Detail in the environment used for the demonstration. |
| Five classmates complete a task unaided | Record pass/fail for each person and where they needed help. |

## Likely questions

- **Where does the CO₂ number come from?** Nowhere yet, deliberately. The `reference_prices` table needs a cited factor per fibre; until it has one, the UI shows "—" instead of a guess. (Aditya: fill this in with sources before the viva, see `REVIEW_NOTES.md` D2.)
- **Why simulated payments and logistics?** Real payouts need RazorpayX and KYC, and no delivery partner offers a student API. Both are simulated *behind the same state machine and checks*, so swapping in the real service changes one module.
- **What stops someone marking their own order paid?** Only the server can, after checking Razorpay's HMAC signature (or in simulated mode, which exists only when no keys are configured). Roles come from the signed JWT, not from the browser.
- **Why no dark mode, chat or e-mail?** Out of scope for v1 (`PRD.md`); listed as future work.
- **What if two buyers click Buy at once?** One conditional `UPDATE … WHERE status='live'` wins; the other gets "Someone else just bought or is buying this lot." The test `test_only_one_of_two_simultaneous_buyers_wins` runs two buyers at once.

## After the demo
`python -m scripts.seed --reset` puts everything back.
