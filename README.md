# Reweave: Textile Waste Upcycling Network for Small Garment Units

**PRJ_53 · Presidency University · Panel 14**

Small garment units throw away tonnes of usable off-cuts because selling a few kilos isn't worth the effort. Reweave makes it a one-minute job:
- a unit photographs its scrap
- AI writes a priced listing
- matched buyers (bag makers, toy makers, artisans) pay online
- Reweave coordinates pickup and delivery
- every delivered order is counted as kilograms kept out of landfill (UN SDG 12 and SDG 8)

| Part | Folder | Stack |
|---|---|---|
| API | [`backend/`](backend/README.md) | FastAPI · SQLAlchemy 2 · Alembic · MySQL 8 (SQLite for tests) · OpenAI · Razorpay |
| Web app (all roles) | [`flow/`](flow/README.md) | React 18 · Vite · plain CSS ("liquid glass") |
| Mobile app (sellers) | [`mobile/`](mobile/README.md) | Flutter 3 |
| Docs | [`docs/`](docs/) | plans, decisions, feature notes with test evidence, demo script, Postman collection |

## Run it in 5 minutes (no keys needed)

Prerequisites: Python 3.11+, Node 18+, and (for the mobile app) Flutter.

```bash
# 1. API on http://localhost:8000  (API docs at /docs)
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                       # for a quick try, set DATABASE_URL=sqlite:///./dev.db
alembic upgrade head
python -m scripts.seed --reset             # demo accounts, 18 lots, 6 orders
uvicorn app.main:app --reload
```

```bash
# 2. Web app on http://localhost:3000  (/api is proxied to :8000)
cd flow
npm ci
npm run dev
```

```bash
# 3. Seller app (optional): Chrome, or an Android emulator (use http://10.0.2.2:8000 there)
cd mobile
flutter pub get
flutter run -d chrome --web-port 5555 --dart-define=API_BASE_URL=http://localhost:8000
```

For the Chrome run, add `http://localhost:5555` to `CORS_ORIGINS` in `backend/.env`.

**Demo accounts** (password `123456` for all; the login page has click-to-fill chips):

| Role | E-mail |
|---|---|
| Garment unit | `factory@reweave.in` |
| Buyer | `buyer@reweave.in` |
| Admin | `admin@reweave.in` |

Without keys the app still works end to end:
- **AI:** with no `OPENAI_API_KEY`, listings come from a rule-based starter draft, and the UI says so.
- **Payments:** with all three Razorpay settings empty, checkout opens in demo mode. Simulate a decline or payment, then follow the order through pickup, delivery and impact. The demo uses the server's reservation and order records and never charges money. With test-mode credentials and a webhook secret configured, checkout waits for verified capture.

Use [the release handover](docs/release-handover.md) to configure provider credentials and the test webhook on the backend host.

## Tests

```bash
cd backend && pytest                       # auth, listings, AI, orders, payments, impact
cd flow && npm run build                   # the web app compiles
cd mobile && flutter analyze && flutter test
backend/.venv/bin/python docs/postman/run_collection.py docs/postman/reweave.postman_collection.json   # the whole journey against a running API
```

## Deploying

| Piece | Where | How |
|---|---|---|
| API | Railway / Render / any Docker host | `backend/Dockerfile`: runs `alembic upgrade head`, then uvicorn on `$PORT`. Mount a volume at `/app/uploads` for photos. |
| Database | Railway MySQL (or any MySQL 8) | Set `DATABASE_URL=mysql+pymysql://user:pass@host:port/db`; note the `+pymysql`. |
| Web | Vercel / Netlify | Root `flow/`; `flow/vercel.json` rewrites every path to the SPA. Set `VITE_API_URL=https://<api-host>` at build time. |
| Mobile | APK | `flutter build apk --dart-define=API_BASE_URL=https://<api-host>` |

API environment variables (see `backend/.env.example`):

| Variable | What it does |
|---|---|
| `DATABASE_URL` | MySQL in production, SQLite locally |
| `JWT_SECRET` | **Must** be a long random value in production |
| `CORS_ORIGINS` | The web app's URL(s), comma-separated |
| `UPLOAD_DIR` | Where photos are stored |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Real AI drafts (optional) |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | Set all three on the backend for test checkout, or leave all three empty for simulation. See the [webhook setup](docs/release-handover.md#enable-razorpay-test-checkout). |
| `PLATFORM_FEE_PERCENT`, `RESERVATION_MINUTES` | 5% fee, 15-minute hold |

## Where to read more

- [`docs/demo-script.md`](docs/demo-script.md): the 10-minute viva walk-through
- [`docs/PRD.md`](docs/PRD.md) → [`TRD.md`](docs/TRD.md) → [`implementation-plan.md`](docs/implementation-plan.md): what was planned and why
- [`docs/architecture.md`](docs/architecture.md), [`docs/flow.md`](docs/flow.md): how the parts connect
- [`docs/decisions.md`](docs/decisions.md): every non-obvious choice with its reason
- [`docs/features/`](docs/features/): one file per phase, with its test checklist and evidence
- [`docs/REVIEW_NOTES.md`](docs/REVIEW_NOTES.md): the original project review and what's still open
