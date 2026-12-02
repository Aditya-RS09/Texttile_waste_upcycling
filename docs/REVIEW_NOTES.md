# PRJ_53 Reweave: review notes

Notes from going through the repo, the Review-1 PPT and the original problem statement. Ordered by priority. File links are relative to this `docs/` folder.

---

## Status after the end-to-end build (28 Oct 2026)

_Added by claude-opus-5-5. The sections below are the original review (17 Oct); this table says where each point stands now._

| Item | Status |
|---|---|
| A1 PPT promises a backend, web, Flutter and docs | ✅ All four exist: `backend/`, `flow/`, `mobile/`, `docs/` |
| A2 Behind the Gantt chart | ✅ Re-scoped and built (`implementation-plan.md`, Phases 1–12) |
| A3 Post scrap and the other missing screens | ✅ Every sidebar item is a working page for all 3 roles |
| A4 Logistics | ✅ Simulated: seller "picked up" → admin "in transit" → "delivered" (`decisions.md`) |
| A5 Missing from the architecture diagram | ✅ Built (admin role, notifications, refunds, photo storage, shared JWT). **Aditya: update the PPT diagram** (`architecture.md` has the new one) |
| B1–B11 Frontend bugs, fake numbers, dead buttons, no API layer, demo passwords, stale code, swatch photos | ✅ Fixed; `src/data/` is deleted, and every number comes from the API |
| C1 Commit history | ✅ From 17 Oct on: one PR per phase with real messages (PRs #1–#14) |
| C2 Repo name typo, `flow/` name, `flow/.file/launch.json`, no top-level README | Partly: top-level `README.md` added. The renames were **not** done (renaming `flow/` would break every link and PR; the repo name is Aditya's call) |
| D1 References slide (6 of 12 papers) | ❌ **Aditya: add the 6 missing references** |
| D2 CO₂ and "62% cheaper" have no source | ❌ **Aditya: give a cited CO₂ factor and new-fabric price per fibre** (they go in `reference_prices`; until then the UI shows "—") |
| D3 "88% of matches useful" needs ratings | ✅ 👍/👎 on matched lots; the buyer dashboard shows the real % |
| D4 Research-gap table ticks | ❌ **Aditya: re-check the wording now that the features exist; cite the competitor columns** |
| D5 Business rules (5% fee, whole lots, simulated payout) | ✅ Built and shown in the UI; add them to the report |
| D6 AI risks | ✅ Price clamping, rule-based fallback, timeout, honest notices; **mention them in the viva** (`demo-script.md`) |
| D7 Privacy | ✅ Phone, e-mail and pickup address are shown only after payment |
| D8 Accessibility | ✅ Badges carry words, icon buttons have labels, skip link, keyboard-only posting tested |

---

## A. Gaps between the PPT and the repo (fix these first)

1. **The PPT promises more than the repo has.** Slide 5 says the repository holds *"the FastAPI backend, the React web app, the Flutter mobile app, the MySQL schema and the project documentation"*. Until `backend/` was added, the repo had only the React app, on fake data. There is still no Flutter app and no docs.
   - Slide 5 also says *"The GitHub link provided has public access permission"*, but the repo `Aditya-RS09/Texttile_waste_upcycling` is **private**. Examiners following the link would get a 404. Either make it public before the review or add the panel as collaborators.
2. **Behind the Gantt chart.** By the chart, the backend, React screens, AI module, Razorpay and Flutter should all be done by R3 (~11 Oct). With about 3.5 weeks to the R4 viva (~13 Nov), re-scope now:
   - Keep Flutter **thin**: login, camera → post scrap, my listings, my orders. The camera flow is the real reason to have a mobile app. Everything else can be web-only.
   - Flutter talks to the same FastAPI endpoints with the same JWT, so there's no extra backend work.
3. **The core feature has no screen.** "Post scrap" (one photo → AI listing) is the whole pitch, but the sidebar shows it as "soon". Also missing: Browse fabric, Listing detail + Buy/checkout (Razorpay Checkout), My listings, Orders, Earnings, Impact, Saved lots, Payments.
4. **Logistics isn't designed.** The original brief explicitly asks for *"logistics coordination"*, and the architecture has a "Delivery Partner" box, but no partner or API is chosen. Recommendation: **simulated logistics** (seller schedules a pickup, an admin/demo button moves the order through `picked_up → in_transit → delivered`). Say so honestly in the viva and list a real partner API as future work.
5. **Missing from the architecture diagram:**
   - an **admin** role: who verifies units/GST, handles disputes and refunds, and drives the simulated delivery?
   - notifications (the bell and "Recent activity" need a source)
   - the cancellation/refund flow
   - where photos are stored (local disk is wiped on most free cloud hosts, so use Cloudinary/S3)
   - how web and mobile share login (JWT bearer token)

## B. Bugs and issues in the current frontend

1. **The demo seller dashboard is empty.** The seller account is named "AT Garments" ([users.js:4](../flow/src/data/users.js)), but every listing and order says "Gupta Garments" ([listings.js:21](../flow/src/data/listings.js), [orders.js:13](../flow/src/data/orders.js)). [SellerDashboard.jsx:17-18](../flow/src/pages/SellerDashboard.jsx) filters **by name**, so "My recent listings" and "Orders received" render nothing. Filter by **id**. The backend links them by `seller_id`, so this goes away once you use the API.
2. **Every number is hard-coded and the same for every user**, including a brand-new signup: KPIs, charts, activity feeds. Some deltas are written directly into JSX, not in `src/data/`:
   - [SellerDashboard.jsx:57-60](../flow/src/pages/SellerDashboard.jsx): "+22% this month", "+₹18,400", "2 added this week"
   - [SellerDashboard.jsx:76](../flow/src/pages/SellerDashboard.jsx): "+23% vs Aug"
   - [BuyerDashboard.jsx:67-70](../flow/src/pages/BuyerDashboard.jsx): "+48 kg this month", "4 dropped in price"

   So the README's line "Only two files need to change" isn't accurate.
3. **Login page proof numbers** (1,240 kg / ₹1.86 L / 342) are hard-coded in [Login.jsx:94-107](../flow/src/pages/Login.jsx). They should come from a public stats endpoint. `SELLER_SUMMARY.liveListings = 7` ([dashboard.js:4](../flow/src/data/dashboard.js)) also doesn't match the listing data.
4. **The fake data contradicts itself:** listings L-1029, L-1012, L-1003 are `live` although they already have paid or delivered orders; L-1035 is `reserved` but its order is `in_transit`. With the backend, buying a lot moves it `live → reserved → sold`.
5. **New signups aren't saved**, so after logout the account can't log in. This is fake-mode only; the backend fixes it.
6. **Dead buttons:** Post new scrap, View my listings, Buy, Edit, Withdraw to bank, Download report, Complete profile, Match preferences, See all / View all, the top search bar, the bell (always "3", [DashboardLayout.jsx:128](../flow/src/components/DashboardLayout.jsx)), "Forgot password?" (plain text) and "Keep me logged in" (the checkbox is ignored) in [Login.jsx:177-183](../flow/src/pages/Login.jsx).
7. **There's no API layer yet.** The README mentions Axios, but it isn't in `package.json`. Add:
   - `npm i axios` and a `src/api/client.js` (baseURL `/api`, `Authorization: Bearer <token>` interceptor, 401 → logout)
   - a dev proxy in `vite.config.js`, so `/api/...` reaches FastAPI without CORS issues:
     ```js
     server: { port: 3000, proxy: { '/api': 'http://localhost:8000', '/uploads': 'http://localhost:8000' } }
     ```
   - loading and error states on each page (network calls can fail; the fake `setTimeout`s can't)
8. **Demo passwords are in the JS bundle** ([users.js](../flow/src/data/users.js)). Remove `DEMO_ACCOUNTS` once you log in through the API. The backend seed creates the same demo accounts.
9. The role lives in `localStorage` and anyone can edit it. That's fine for routing the UI, but never trust it. The backend checks the role from the JWT on every request.
10. **Stale or dead code:**
    - The comment at [AuthContext.jsx:58](../flow/src/context/AuthContext.jsx) says the role is `'factory'`, but the code (and the backend) uses `'seller'`.
    - `listingsByFactory`, `getListing`, `FIBRE/WEIGHT/GRADE/SORT_OPTIONS`, `ordersForFactory`, `ordersForBuyer` are never used.
    - The README says `cd reweave`, but the folder is now `flow/`.
11. Listing "photos" are colour swatches. When wiring the API, render `<img src={listing.photoUrl}>` and keep the swatch as the placeholder.

## C. Repo and process hygiene

1. **Commit history.** All 12 commits fall between 7 and 25 Sep, with messages like "a", "w", "new". Several of them only delete comment blocks. Slide 5 says code is *"committed regularly so that progress can be verified at every review"*, and examiners may open the history. From now on, use one commit per feature with a real message (e.g. `Add Post Scrap page with photo upload`).
2. The repo name has a typo ("Texttile"). `flow/` is an unclear name; `web/` or `frontend/` is better. `flow/.file/launch.json` is an odd leftover. Add a **top-level README** explaining the layout (`web/`, `backend/`, `mobile/`, `docs/`) and how to run each part.

## D. PPT and report content

1. **The references slide lists only 6 of the 12 papers** from the literature review. Missing: Niinimäki et al. (2020), Sandin & Peters (2018), Rausch & Kopplin (2021), Radford et al. (2021, CLIP), OpenAI (2023, GPT-4 Technical Report), Ricci, Rokach & Shapira (2015).
2. **Impact numbers have no source.** "1,240 kg CO₂ avoided" for 164 kg of fabric implies ≈7.5 kg CO₂ per kg. Which study is that from? The same goes for "62% cheaper than new fabric". Pick a cited CO₂ factor per fibre and a reference price table for new fabric, and put both in the report. The backend has a `reference_prices` table for exactly this.
3. **"88% of matches rated useful" needs a way to rate matches.** Either add 👍/👎 on matched lots or drop the metric.
4. **The research-gap table** gives PRJ_53 ✔ on all five features before any of them exist. Word it as "planned / in progress" at this stage, and cite where the competitor ✔/✘ marks come from.
5. **State the business rules.** A 5% platform fee (implied by the order data: ₹264 on ₹5,280), whole-lot purchases only, and when sellers get paid. A real "Withdraw to bank" needs RazorpayX/Route plus KYC, which isn't realistic for a student project, so present it as a **simulated settlement** in Razorpay test mode.
6. **AI risks to cover in the viva:**
   - The OpenAI API is paid, so budget for the key.
   - A vision call takes a few seconds, so show a loader. It still fits the "under 60 seconds" target.
   - If the call fails, fall back to a manual form.
   - Prices are **clamped by a rule-based table** (fibre × grade), not taken raw from the model. That makes the price explainable.
7. **Privacy:** hide phone numbers and pickup addresses until an order is paid.
8. **Small accessibility points:** emoji-only icons have no text labels, and order/payment badges rely on colour alone.

---

### What the backend now gives you to plug into

See [`backend/README.md`](../backend/README.md) and [`BACKEND_PLAN.md`](BACKEND_PLAN.md). The API returns **camelCase JSON with the same field names and enums as `src/data/*.js`** (`businessType`, `pricePerKg`, `picked_up`, `in_transit`...), so wiring mostly means swapping imports for `axios` calls. Interactive API docs run at `http://localhost:8000/docs`.
