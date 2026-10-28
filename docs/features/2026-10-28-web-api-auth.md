# Feature: Web app on the real API + real auth (Phase 6)

_Started 2026-10-28 · claude-opus-5-5 · Status: ✅ merged (PR #4); browser checks done 2026-10-28_

## Goal
The React app logs in and signs up against FastAPI instead of fake data, and gains the shared plumbing every later screen needs.

## Changes
| File | What changed |
|---|---|
| `flow/src/api/session.js` | new: token and cached user in localStorage ("keep me logged in") or sessionStorage |
| `flow/src/api/client.js` | new: axios instance, bearer token, 401 → logout (except a failed login), `apiError()`, `mediaUrl()` |
| `flow/src/context/AuthContext.jsx` | real `login` / `signup` / `logout`, `/auth/me` re-check, `homeFor(role)` incl. admin |
| `flow/src/pages/Login.jsx`, `Signup.jsx` | async submit, server error messages, working "Keep me logged in", session-expired notice, aria |
| `flow/src/App.jsx`, `components/ProtectedRoute.jsx` | `/admin` area, logged-in users are kept off the auth pages, unknown URL → own dashboard |
| `flow/src/pages/AdminHome.jsx` | new: minimal admin landing page |
| `flow/src/components/StateView.jsx`, `Toast.jsx` | new: loading/empty/error view; toast provider |
| `flow/src/components/DashboardLayout.jsx` | admin menu, removed the fake "3" on the bell, aria labels, logout toast |
| `flow/src/styles/global.css` | state/skeleton, toasts, focus ring, auth notices, **bottom tab bar under 660 px** |
| `flow/src/data/users.js` | `DEMO_ACCOUNTS` removed; demo chips now use the seeded accounts (+ admin) |
| `flow/vite.config.js`, `package.json` | `/api` + `/uploads` proxy to :8000; axios 1.21 |

## Test checklist
- [x] `npm run build` passes
- [x] playwright-cli checks (run 2026-10-28 against a freshly seeded API, Chrome):
  - [x] signup (buyer, 2 steps) → `/buyer` "Welcome back, Check Bags Co", token in localStorage
  - [x] refresh keeps the session
  - [x] logout → `/login`, token removed
  - [x] a wrong password shows the server's "Wrong email or password."
  - [x] "keep me logged in" off → token in sessionStorage only
  - [x] the admin lands on `/admin`; a buyer opening `/seller` or an unknown URL lands on `/buyer`
  - [x] a bad token → `/login` with "Your session ended. Please log in again."
  - [x] no horizontal scroll at 360 px on login, signup and all 3 dashboards. **Bug found and fixed:** the seller and buyer dashboards were 544 px wide on a 360 px phone, because grid columns don't shrink below their content and the orders table pushed the left column out. Fix: `.dash-split > * { min-width: 0 }` in `global.css` (shipped with Phase 7).

## Rollback
Revert the PR. No backend change.
