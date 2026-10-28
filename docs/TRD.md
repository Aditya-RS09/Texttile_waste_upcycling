# TRD: Reweave (PRJ_53)

_Last updated: 2026-10-28 · claude-opus-5-5_

## Tech stack
The university brief fixes the core stack (React, FastAPI, MySQL, Flutter, Razorpay). Everything below either follows the brief or is the smallest addition that does.

| Layer | Choice | Why | Alternatives considered |
|---|---|---|---|
| Web frontend | React 18 + Vite + React Router 6, existing `global.css`, **axios** | already built, with its own design system | Next.js, Tailwind/shadcn (would mean a rewrite) |
| Mobile | Flutter: `http`, `image_picker`, `flutter_secure_storage`, plain `setState` + one `ChangeNotifier` | required by the brief; the app is small | Riverpod/Bloc (overkill for 5 screens) |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2 | brief; scaffold already merged (PR #1) | Django |
| Database | MySQL 8 (SQLite only for tests) | brief | Postgres |
| Auth | JWT bearer (PyJWT) + bcrypt, role checked from the DB | one token for web and mobile | cookie sessions (awkward on mobile) |
| AI | OpenAI vision model, structured JSON output, **rule-based fallback** | PPT names OpenAI; fallback per scope decision | Claude, local CLIP |
| Payments | Razorpay test mode (Orders API, Checkout.js, signature verify, webhook) + **simulated mode** when keys are absent | brief | Stripe |
| Photos | local `uploads/` behind a `storage` interface; Cloudinary in production | simple now, swappable later | S3 |
| Hosting | **Proposed:** Railway (API + MySQL), Vercel (web). TBD, see open questions | both have MCP access from this setup | Render, Netlify |
| Testing | pytest (API); `playwright-cli` (web flows); `flutter test` | matches your global rules | Cypress |

## System overview
React (web) and Flutter (mobile) call one FastAPI app at `/api/*` with a bearer token. FastAPI owns all business rules and talks to MySQL, the photo storage, OpenAI and Razorpay. Neither client touches a secret. Details: `architecture.md`.

## Data
- Stored in MySQL: users, listings + photos, saved lots, orders, payments, order events, impact records, notifications, reference prices (`backend-schema.md`).
- Photos are on disk (dev) or in Cloudinary (prod); only URLs go in the DB.
- Access: every route checks role **and** ownership. Phone numbers and pickup addresses are shown to the other party only after payment.

## APIs and integrations
| Service / endpoint | Purpose | Auth |
|---|---|---|
| `/api/auth/*` | signup, login, me | public / bearer |
| `/api/users/me`, `/api/uploads/photo` | profile, photo upload | bearer |
| `/api/ai/describe` | photo + basics → listing draft | bearer, seller |
| `/api/listings*`, `/api/saved` | CRUD, browse, matched, saves | bearer (browse: any role) |
| `/api/orders*`, `/api/payments/*` | buy, verify, webhook, status moves | bearer; webhook uses a Razorpay signature |
| `/api/seller/*`, `/api/buyer/*`, `/api/public/stats` | dashboards, report CSV, withdraw | bearer / public |
| `/api/notifications*`, `/api/admin/*` | bell, admin tools | bearer; admin role |
| OpenAI API | vision → JSON draft | server-side key |
| Razorpay API + Checkout.js | order create, checkout, webhook | key id public, secrets server-side |

## Non-functional requirements
- **Performance:** pages < 2 s. Lists paginate at 12 items, query columns are indexed, photos are resized to ≤ 1024 px and served as thumbnails in lists.
- **Security and privacy:**
  - secrets only in env vars
  - order amounts computed on the server
  - Razorpay signature checked on verify and on the webhook
  - uploads checked for type and size (≤ 5 MB), then re-encoded
  - simulated payment is impossible when real keys are set
  - login rate limit (should)
- **Accessibility:** labels on icon-only buttons, visible focus, AA contrast, badges that carry text and not only colour, full keyboard use.
- **Scale:** a demo with tens of users and a few hundred listings. A single API instance is enough.

## Environments and deployment
- **Local:** `backend/` with MySQL via Docker or Homebrew (SQLite works for a quick run); `flow/` via `npm run dev` with a Vite proxy to `:8000`; Flutter on Chrome/macOS.
- **Production (proposed):** Railway runs the API + MySQL and runs `alembic upgrade head` on deploy; Vercel builds `flow/` with `VITE_API_URL`. Secrets live in each host's env settings, never in the repo.

## Risks and unknowns
- The installed `openai` SDK is v3.x, so check its API with Context7 before writing the AI module.
- No MySQL or Docker on this machine. Verify migrations on Homebrew MySQL or Railway before the demo.
- No Xcode or Android Studio here. Flutter gets verified in Chrome/macOS; an Android APK needs the Android SDK installed.
- Razorpay webhooks need a public URL (a tunnel or the deployed API).
- 16 days to the viva, so phases must stay small and parallel where possible.
- Concurrent edits in `flow/` by Aditya could conflict.
- CO₂ and price reference numbers have no sources yet.
