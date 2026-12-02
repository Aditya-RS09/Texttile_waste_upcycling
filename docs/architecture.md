# Architecture

_Last updated 2026-12-02 · GPT-6_

## Map
```mermaid
flowchart LR
  Web[React web<br/>flow/] -->|/api + Bearer JWT| API[FastAPI<br/>backend/app]
  Mobile[Flutter seller app<br/>mobile/] -->|/api + Bearer JWT| API
  API --> DB[(MySQL 8)]
  API --> Store[(Listing photos<br/>Persistent upload volume)]
  API -.->|vision draft| OpenAI
  API -.->|Create order, fetch capture, refund| Razorpay
  Razorpay -.->|Signed webhooks| API
  Web -.->|Checkout.js| Razorpay
```

## Parts
| Part | Responsibility | Lives in | Talks to |
|---|---|---|---|
| Web app | all buyer, seller and admin screens; checkout (`components/Checkout.jsx`) | `flow/src/` | API, Razorpay Checkout.js (loaded only in real-payment mode) |
| Mobile app | seller: login, camera post (AI draft), my listings, my orders (+ mark picked up) | `mobile/lib/` | API |
| API | rules: auth, roles, pricing, orders, payments, impact | `backend/app/` | DB, storage, OpenAI, Razorpay |
| Routers | HTTP endpoints, one file per area | `backend/app/routers/` | services, models |
| Services | business logic (money, ai, pricing, matching, payments, impact, notifications) | `backend/app/services/` | models, external APIs |
| Models | tables (SQLAlchemy) | `backend/app/models/` | MySQL |
| Migrations | schema history | `backend/alembic/versions/` | MySQL |

## Data flow
- **Post scrap:** upload produces a full image and thumbnail. The AI or fallback generates an editable draft. The published listing links to the primary photo, and the web editor can replace it.
- **Buy:** FastAPI reserves the lot and creates a Razorpay order with the server-calculated amount. A signed checkout callback triggers a provider lookup, or a signed webhook arrives directly. Both feed the same locked transaction. An authorization can be rechecked from the buyer order, and a verified capture marks the order paid and the lot sold.
- **Deliver:** seller `picked_up` → admin `in_transit`, `delivered` → impact record (once) → dashboards read the aggregates.

## External services
| Service | Used for | Where config and secrets live |
|---|---|---|
| OpenAI | image → listing draft | `OPENAI_API_KEY` in `backend/.env` / host env |
| Razorpay (test mode) | orders, checkout, webhook | `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` |
| Railway / Render (proposed) | API container (`backend/Dockerfile`) + MySQL; a volume at `/app/uploads` for photos | host dashboard env vars (`README.md` table) |
| Vercel / Netlify (proposed) | the web app (`flow/vercel.json`, `VITE_API_URL`) | host dashboard |

## Where things go
- **New endpoint:** `backend/app/routers/<area>.py` → `include_router` in `main.py`; schemas in `schemas/<area>.py` (extend `CamelModel`); logic in `services/`; tests in `backend/tests/test_<area>.py`.
- **Schema change:** model → `alembic revision --autogenerate` → review → test (see `backend-schema.md`).
- **New web page:** `flow/src/pages/<Role><Name>.jsx`, route in `App.jsx`, a menu item in `DashboardLayout.jsx`. Load data with `useApi()` (`src/hooks/`), print with `src/lib/format.js` and `labels.js`, and show `StateView` for loading/empty/error. Styles go in `global.css` section "8b. APP PAGES". Pages shared by roles (orders, order detail, impact) take a `role` prop.
- **Mobile:** screens in `mobile/lib/screens/`, every API call in `mobile/lib/api/api_client.dart`, tests in `mobile/test/` (MockClient), the live journey in `mobile/test/live_api_test.dart`.
