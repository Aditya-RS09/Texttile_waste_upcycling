# PRD: Reweave (PRJ_53)

_Last updated: 2026-10-28 · claude-opus-5-5_

## Problem
Small garment units in India throw away or burn fabric off-cuts every day. Bag makers, toy makers, artisans and students want exactly this fabric but can't find it. Listing it is the blocker: a factory worker has to write descriptions, guess a price and hunt for buyers. The project needs to work end to end by the R4 viva (~13 Nov 2026).

## Users
- **Seller (garment unit):** owner or worker on the factory floor, mostly on a phone, low patience for typing. Wants scrap gone and paid for.
- **Buyer:** bag/toy maker, artisan, student, mostly on a laptop. Wants usable fabric at a fair price, delivered.
- **Admin (platform operator):** verifies units, coordinates pickup and delivery (simulated), handles refunds.

## Goals (PPT slide 15 targets)
- All 6 modules work end to end: login, listings, AI, orders, payments, impact
- ≥ 85% of AI descriptions published without editing (measured over 50 test listings)
- 0 false "paid" orders, including a tampered payment callback
- Posting a lot takes < 60 s; pages load in < 2 s
- One account works on web and mobile
- Exactly 1 impact record per delivered order
- 5 of 5 classmates finish a task without help

## Non-goals (v1)
- A real delivery-partner API (logistics is simulated by the admin)
- Real bank payouts (withdraw is a simulated settlement) and live Razorpay (test mode only)
- Buying part of a lot; buyer–seller chat; ratings and reviews
- Email or SMS (forgot-password is dev-only)
- Buyer flows in the mobile app (mobile is seller-only)
- Dark mode, multiple languages

## Core features (v1)
| Feature | Why it matters | Priority |
|---|---|---|
| Sign up / log in (web + mobile, same account) | everything sits behind roles | must |
| Post scrap: photo + weight/fibre/colour → AI draft → edit → publish | the core pitch | must |
| AI fallback when no key / AI fails | posting must never block | must |
| Browse with filters, sort, search; listing detail | buyers find fabric | must |
| Buy a lot: reserve → pay (Razorpay or simulated) → verified server-side | money + "0 false PAID" | must |
| Order tracking: placed → paid → picked up → in transit → delivered | logistics in the brief | must |
| Admin: verify units, advance deliveries, refund | someone has to run logistics | must |
| Impact records + seller/buyer dashboards on real data | "measured automatically" | must |
| My listings (edit / withdraw), Orders, Earnings, Payments, Impact pages | every sidebar item works | must |
| Matched-for-you + match preferences | the matching claim | should |
| Notifications bell + activity feed | feedback on every event | should |
| Saved lots | buyer convenience | should |
| Profile / complete profile (GST, pickup address) | "Verified unit" + profile strength | should |
| Download report (CSV) | seller asked for it on the dashboard | should |
| Flutter thin app: login, camera post, my listings, my orders | the brief asks for mobile | should |
| Match feedback 👍/👎 ("matches rated useful") | backs a PPT metric | could |
| Forgot password (dev-mode reset link) | the login page has the link | could |

## User stories
- As a seller, I take one photo, type the weight, and get a priced listing I can publish in under a minute.
- As a seller, I edit or withdraw a lot that hasn't sold.
- As a seller, I see which orders to pack, mark them picked up, and see my payout.
- As a seller, I see kg saved and ₹ earned, and download them as a report.
- As a buyer, I filter by fibre, weight and grade, sort by price, and search by keyword.
- As a buyer, I see lots matched to my interests and tune those interests.
- As a buyer, I pay by UPI/card, and the lot is held for me while I pay.
- As a buyer, I follow my order until delivery and see the impact of what I bought.
- As an admin, I verify a unit and move orders through pickup and delivery.
- As any user, I get a notification when something happens to my lot or order.

## Success metrics
Same as Goals, checked at the viva by: a live demo, an SQL check (impact rows = delivered orders), a tampered-signature test, a stopwatch on posting, and devtools timings.

## Open questions
- **CO₂ factor and new-fabric price per fibre:** which sources? (Aditya must supply citations; placeholders until then.)
- **Hosting:** OK to deploy on Railway (API + MySQL) and Vercel (web) under your accounts?
- **OpenAI budget:** whose key and what spend cap for demo and testing?
- **Is Aditya still editing `flow/`?** If yes, we need to agree on who changes what, to avoid merge conflicts.
- **Repo visibility:** slide 5 says public but the repo is private. Aditya decides.
