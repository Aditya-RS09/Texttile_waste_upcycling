# Reweave backend (FastAPI + MySQL)

The API for PRJ_53, *Textile Waste Upcycling Network for Small Garment Units*.
The React app (`../flow`) and the Flutter app both talk to this. The full feature checklist is in [`../docs/BACKEND_PLAN.md`](../docs/BACKEND_PLAN.md).

**Status:** auth, photo upload, listings (browse, CRUD, saves) the AI draft (OpenAI or rule-based fallback), orders + payments (Razorpay test mode, or simulated without keys), fulfilment (pickup → delivered, refunds), notifications, admin verification, impact records, dashboards, matching, profile, withdraw and the CSV report are done. **The backend plan (Phases 1–5) is complete**; next are the web screens (Phases 6–10) (see `docs/implementation-plan.md`).

## Run it

Needs Python 3.11+ and MySQL 8 (Docker is the easiest way to get MySQL).

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # then edit JWT_SECRET etc.

docker compose up -d              # MySQL 8 on localhost:3306 (user/pass/db: reweave)
alembic upgrade head              # create the tables
python -m scripts.seed            # demo accounts + 10 lots + 6 orders
uvicorn app.main:app --reload     # http://localhost:8000
```

- Interactive API docs: **http://localhost:8000/docs**. Log in with `POST /api/auth/login`, copy the `token`, click **Authorize**, and paste it.
- `GET /api/health` returns `{"status":"ok","db":"ok"}` once MySQL is reachable.
- **No Docker?** Either install MySQL locally (`brew install mysql`) and create the `reweave` user/database, or for a quick try set `DATABASE_URL=sqlite:///./dev.db` in `.env`. The models are portable, but the project uses MySQL, so test against MySQL before the demo.
- Re-seed from scratch: `python -m scripts.seed --reset` (**wipes every table**).

### Demo accounts (password `123456`)

| Role | Email | Name |
|---|---|---|
| seller | `factory@reweave.in` | AT Garments (owns L-1041, L-1038, L-1035) |
| seller | `shakti@reweave.in`, `anand@reweave.in`, `nova@reweave.in` | the other factories |
| buyer | `buyer@reweave.in` | Kalaa Bags |
| buyer | `tinythreads@reweave.in`, `rasa@reweave.in` | other buyers |
| admin | `admin@reweave.in` | verifies units, drives simulated delivery |

## Tests

```bash
pytest
```

They use an in-memory SQLite database, so no MySQL is needed. They cover signup/login, validation, JWT tampering, `require_role`, and that the seed data links lots and orders to the right seller.

## Layout

```
app/
  main.py            app, CORS, /uploads static files, router list, /api/health
  core/config.py     settings from .env (DB URL, JWT, Razorpay, OpenAI keys)
  core/security.py   bcrypt password hashing, JWT create/decode
  core/deps.py       get_current_user, require_role(UserRole.seller, ...)
  db/                SQLAlchemy Base + session (get_db)
  models/            all tables: users, listings, listing_photos, saved_listings, orders,
                     payments, order_events, impact_records, notifications, reference_prices
  schemas/           Pydantic request/response models (camelCase JSON)
  routers/auth.py    POST /api/auth/signup, POST /api/auth/login, GET /api/auth/me
  routers/uploads.py POST /api/uploads/photo (seller; resize + thumbnail + swatch)
  routers/listings.py browse / mine / detail / create / edit / withdraw, save + /api/saved
  services/money.py  rupees <-> paise, order amount / 5% fee / payout
  services/storage.py where photos live (local uploads/ now; swap for Cloudinary later)
  routers/ai.py      POST /api/ai/describe (seller): photo + weight/fibre/colour -> priced draft
  services/ai_service.py   OpenAI vision call (structured output) + rule-based fallback
  services/pricing.py      reference price x grade, clamps the AI's price
  services/draft_tokens.py signs drafts so `ai_kept` can't be faked
  routers/orders.py  POST /api/orders (reserve + checkout), GET /api/orders, GET /api/orders/{id}
  routers/payments.py POST /api/payments/verify | webhook | simulate (simulate = 404 when keys set)
  services/orders.py  atomic reserve, mark paid/failed, expiry of 15-min holds
  services/payments.py Razorpay order create + signature checks + refunds (or simulated ids)
  services/order_rules.py   who may move an order where; allowedActions; contact reveal
  services/fulfilment.py    move(): pickup / transit / delivered / cancel / refund
  services/notifications.py notify() + ₹ formatting; routers/notifications.py (🔔)
  routers/admin.py   GET /api/admin/units, PATCH /api/admin/users/{id}/verify
  routers/dashboard.py  /seller/summary|chart|activity|withdraw|report.csv, /buyer/summary|chart|activity, /public/stats
  routers/users.py   PATCH /api/users/me (profile; profileScore + profileMissing on the user)
  services/impact.py | dashboard.py | matching.py | profile.py
alembic/             migrations (0001 initial schema, 0002 fulfilment timestamps + refund id, 0003 match feedback + payout settlement)
scripts/seed.py      demo data, ported from flow/src/data/*.js
tests/
```

## Conventions (keep these, since the frontend depends on them)

- **JSON is camelCase.** Every schema extends `CamelModel` (`business_type` → `businessType`), matching the field names in `flow/src/data/*.js`.
- **Enum values equal the frontend's:** order status `placed / paid / picked_up / in_transit / delivered / cancelled / refunded`, payment `pending / paid / failed / refunded`, listing `draft / live / reserved / sold / withdrawn`, weight class `Light / Medium / Heavy`, grade `A / B / C`.
- **Money is stored as integer paise** (`*_paise` columns). Convert with `services/money.py`. Compute order amounts **only on the server** (`order_amounts()`).
- **Display IDs** are `L-<id>` and `ORD-<id>` (`listing.code`, `order.code`); the seed keeps the same numbers as the React demo.
- Timestamps are stored as naive UTC.
- Roles are checked from the database on every request (`require_role`), never trusted from the client.

## Adding a feature (the loop)

1. Model change in `app/models/` → `alembic revision --autogenerate -m "what changed"` → read the generated file → `alembic upgrade head`
2. Request/response schemas in `app/schemas/` (extend `CamelModel`)
3. Router in `app/routers/`, protected with `Depends(get_current_user)` or `Depends(require_role(...))`
4. `app.include_router(...)` in `app/main.py`
5. A test in `tests/`

## Connecting the React app (`../flow`)

1. Proxy `/api` to FastAPI in `flow/vite.config.js`, so no CORS setup is needed in dev:
   ```js
   server: { port: 3000, proxy: { '/api': 'http://localhost:8000', '/uploads': 'http://localhost:8000' } }
   ```
2. `npm i axios`, then create `src/api/client.js`:
   ```js
   import axios from 'axios'
   const api = axios.create({ baseURL: '/api' })
   api.interceptors.request.use((cfg) => {
     const token = localStorage.getItem('reweave_token')
     if (token) cfg.headers.Authorization = `Bearer ${token}`
     return cfg
   })
   export default api
   ```
3. In `AuthContext.jsx`, `login()` and `signup()` become `async`: call `api.post('/auth/login', { email, password })` / `api.post('/auth/signup', form)`, save `data.token` as `reweave_token` and `data.user` as `reweave_user`, and show `err.response.data.detail` on failure. On app start, call `GET /auth/me` to check that the saved token still works.
4. Dashboards: swap the `../data/*` imports for `useEffect` + `api.get(...)` as each endpoint lands.

## Secrets

`.env` is git-ignored. Never commit real keys. The OpenAI and Razorpay keys are only used on the server (PPT slide 12). Use Razorpay **test mode** keys for the project.
