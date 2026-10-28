# Feature: Web app on the real API + real auth (Phase 6)

_Started 2026-10-28 · claude-opus-5-5 · Status: code done, browser checks pending_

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
- [ ] playwright-cli checks with screenshots:
  - signup → dashboard
  - logout → login
  - a wrong password shows the server message
  - refresh keeps the session
  - "keep me logged in" off → the session ends when the browser closes
  - the admin lands on `/admin`
  - no horizontal scroll at 360 px

## Rollback
Revert the PR. No backend change.
