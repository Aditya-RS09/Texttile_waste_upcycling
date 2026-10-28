/* ==========================================================================
   session.js  —  WHERE THE LOGIN IS KEPT IN THE BROWSER
   --------------------------------------------------------------------------
   "Keep me logged in" ticked   -> localStorage   (survives closing the browser)
   "Keep me logged in" unticked -> sessionStorage (gone when the browser closes)

   Only the JWT and a cached copy of the user live here. The cached user lets
   the app paint instantly on reload; AuthContext re-checks it with /auth/me.
   The role in here is only used for routing; the API checks the real role.
   ========================================================================== */

const TOKEN_KEY = 'reweave_token'
const USER_KEY = 'reweave_user'

// whichever storage currently holds the token (local wins if both somehow do)
function activeStore() {
  if (localStorage.getItem(TOKEN_KEY)) return localStorage
  if (sessionStorage.getItem(TOKEN_KEY)) return sessionStorage
  return null
}

export function getToken() {
  return activeStore()?.getItem(TOKEN_KEY) ?? null
}

export function getSavedUser() {
  const raw = activeStore()?.getItem(USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null // corrupted entry: behave as logged out
  }
}

export function saveSession(token, user, remember) {
  clearSession()
  const store = remember ? localStorage : sessionStorage
  store.setItem(TOKEN_KEY, token)
  store.setItem(USER_KEY, JSON.stringify(user))
}

// refresh the cached user (e.g. after /auth/me or a profile edit) without moving storages
export function updateSavedUser(user) {
  activeStore()?.setItem(USER_KEY, JSON.stringify(user))
}

export function clearSession() {
  for (const store of [localStorage, sessionStorage]) {
    store.removeItem(TOKEN_KEY)
    store.removeItem(USER_KEY)
  }
}
