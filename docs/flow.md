# Flow

_Last updated: 2026-10-28 · claude-opus-5-5_

How execution moves between files and functions on the main paths. Only paths that exist today are listed; each phase adds its own.

## User logs in (API side, live since PR #1)
1. `backend/app/routers/auth.py` → `login()` receives `LoginIn` (`schemas/auth.py`, camelCase aliases).
2. It looks the user up by lower-cased email and checks the password with `core/security.py` → `verify_password()` (bcrypt).
3. `_token_response()` → `create_access_token()` signs a JWT (`sub` = user id, 7-day expiry) and returns `{token, user: UserOut}`.

Failure handling: an unknown email and a wrong password both return 401 "Wrong email or password." (no account discovery). Validation errors return 422.

## Any protected request (API side)
1. `core/deps.py` → `get_current_user()`: `HTTPBearer` reads the header → `decode_access_token()` → loads the `User` from the DB.
2. `require_role(...)` checks the **DB** role, not the token claim.

Failure handling: no/invalid/expired token → 401 with `WWW-Authenticate: Bearer`; wrong role → 403.

## User logs in (web side, still fake until Phase 6)
1. `flow/src/pages/Login.jsx` → `handleSubmit()` → `useAuth().login()`.
2. `flow/src/context/AuthContext.jsx` → `login()` checks `DEMO_ACCOUNTS` in `src/data/users.js`, then `persist()` saves the user to localStorage.
3. `ProtectedRoute.jsx` routes by `user.role`.

Phase 6 replaces step 2 with `POST /api/auth/login` via `src/api/client.js`.
