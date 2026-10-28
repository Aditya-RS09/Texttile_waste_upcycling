/* ==========================================================================
   AuthContext.jsx  —  WHO IS LOGGED IN
   --------------------------------------------------------------------------
     const { user, login, signup, logout, homePath } = useAuth()

   Flow:
     Login.jsx  -> login()  -> POST /api/auth/login  -> saveSession() -> user
     Signup.jsx -> signup() -> POST /api/auth/signup -> saveSession() -> user
     app start  -> cached user shows instantly, GET /api/auth/me re-checks it
     any 401    -> client.js clears the session -> handler below -> /login
   ========================================================================== */

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import api, { setUnauthorizedHandler } from '../api/client.js'
import { clearSession, getSavedUser, getToken, saveSession, updateSavedUser } from '../api/session.js'

const AuthContext = createContext(null)

export function useAuth() {
  return useContext(AuthContext)
}

// each role's home screen; also used after login/signup and by unknown URLs
export const HOME_BY_ROLE = { seller: '/seller', buyer: '/buyer', admin: '/admin' }
export function homeFor(role) {
  return HOME_BY_ROLE[role] ?? '/login'
}

export function AuthProvider({ children }) {
  const navigate = useNavigate()

  const [user, setUser] = useState(() => (getToken() ? getSavedUser() : null))
  // only block rendering when there is a token but no cached user to show yet
  const [loading, setLoading] = useState(() => Boolean(getToken() && !getSavedUser()))

  // what "your session ended" means for the UI; client.js calls this on a 401
  useEffect(() => {
    setUnauthorizedHandler(() => {
      setUser(null)
      navigate('/login', { replace: true, state: { expired: true } })
    })
    return () => setUnauthorizedHandler(null)
  }, [navigate])

  // re-check the saved token once on start (catches expired tokens and role/profile changes)
  useEffect(() => {
    if (!getToken()) return
    api
      .get('/auth/me')
      .then(({ data }) => {
        setUser(data)
        updateSavedUser(data)
      })
      .catch(() => {
        // 401 is handled by the interceptor; on a network error keep the cached user
      })
      .finally(() => setLoading(false))
  }, [])

  /* Throws on failure; the page shows apiError(err). Returns the user on success. */
  const login = useCallback(async (email, password, remember = true) => {
    const { data } = await api.post('/auth/login', { email, password })
    saveSession(data.token, data.user, remember)
    setUser(data.user)
    return data.user
  }, [])

  /* form = Signup.jsx state; only the fields the API knows are sent */
  const signup = useCallback(async (form) => {
    const { data } = await api.post('/auth/signup', {
      name: form.name.trim(),
      email: form.email.trim(),
      password: form.password,
      role: form.role,
      city: form.city.trim(),
      phone: form.phone.trim(),
      businessType: form.businessType,
    })
    saveSession(data.token, data.user, true) // a brand-new account stays logged in
    setUser(data.user)
    return data.user
  }, [])

  const logout = useCallback(() => {
    clearSession()
    setUser(null)
  }, [])

  // for later phases (profile edits): keep context + cache in sync
  const replaceUser = useCallback((next) => {
    setUser(next)
    updateSavedUser(next)
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, signup, logout, replaceUser, homePath: homeFor(user?.role) }),
    [user, loading, login, signup, logout, replaceUser]
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
