# Reweave: web app

**Textile Waste Upcycling Network for Small Garment Units** · Project ID `PRJ_53`

The React (Vite) web app for all three roles: garment units (sellers), buyers and the admin. It talks only to the FastAPI backend in `../backend`; there's no fake data left in it.

## Run it

Start the backend first (`../backend/README.md`), then:

```bash
npm ci
npm run dev        # http://localhost:3000, with /api and /uploads proxied to localhost:8000
npm run build      # production build in dist/; set VITE_API_URL=https://your-api-host when the API lives elsewhere
```

Demo accounts (created by `python -m scripts.seed` in the backend; all use password `123456`). The login page lists them as click-to-fill chips.

| Role | E-mail |
|---|---|
| Garment unit (seller) | `factory@reweave.in` |
| Buyer | `buyer@reweave.in` |
| Admin | `admin@reweave.in` |

## Screens

| Role | Pages |
|---|---|
| Public | Login (live platform numbers), Sign up (2 steps), Forgot password (help page) |
| Seller | Dashboard · Post scrap (photo → AI draft → publish) · My listings · Edit listing · Orders + detail (Mark picked up) · Earnings (withdraw, CSV report) · Impact · Settings |
| Buyer | Dashboard (matched lots with 👍/👎) · Browse · Listing detail (save, buy) · Saved lots · My orders + detail (Pay now, Cancel) · Payments · Impact · Settings (match preferences) |
| Admin | Overview (to-do counts) · Units (verify) · Orders + detail (in transit, delivered, refund) |

Every logged-in page has the 🔔 notifications dropdown and a top-bar search (buyer → Browse, seller → My listings, admin → Units). Under 660 px the sidebar becomes a bottom tab bar.

## Code map

```
src/
  main.jsx, App.jsx          router + every route (the route list is at the top of App.jsx)
  api/client.js              axios: base URL, Bearer token, 401 -> logout, apiError(), mediaUrl()
  api/session.js             where the token lives ("keep me logged in" = localStorage, else sessionStorage)
  context/AuthContext.jsx    who is logged in: login / signup / logout / replaceUser
  hooks/useApi.js            load + loading/error/reload for any GET
  lib/format.js              ₹ (Indian grouping), kg, dates, "2 h ago"; null -> "—"
  lib/labels.js              API status values -> words + badge colours; fibre/grade lists
  components/                layout (DashboardLayout, NotificationBell), Checkout, ListingForm, ListingCard,
                             OrderList, Modal/ConfirmDialog, StateView (loading/empty/error), Toast, ...
  pages/                     one file per screen (Seller*, Buyer*, Admin*, OrdersPage, OrderDetail, ...)
  styles/global.css          the whole look; section 1 = design tokens, 8b = app pages, 9 = responsive
  demoAccounts.js            the login page's click-to-fill demo accounts
```

## How a page gets its data

```jsx
const { data, error, loading, reload } = useApi('/listings/mine', { status: 'live' })
if (loading && !data) return <StateView status="loading" />
if (error) return <StateView status="error" message={error} onAction={reload} />
```

Writes go through `api.post / patch / delete` from `api/client.js`; show `apiError(err)` in a toast or a notice. Buttons that change an order come only from the order's `allowedActions`, so the page never offers a move the server would refuse.

## Payments

`components/Checkout.jsx` asks the server to create the order. If the server has Razorpay keys, the real Razorpay Checkout opens and the payment is verified on the server. Without keys, an honest "simulated payment" dialog is used instead (no money moves). Nothing in the browser can mark an order paid by itself.

## More

Project docs (plans, decisions, feature notes with test evidence) are in `../docs/`.
