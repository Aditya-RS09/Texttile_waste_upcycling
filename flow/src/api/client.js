/* ==========================================================================
   client.js  —  THE ONE WAY THE WEB APP TALKS TO THE FASTAPI BACKEND
   --------------------------------------------------------------------------
     import api, { apiError, mediaUrl } from '../api/client.js'
     const { data } = await api.get('/listings', { params: { sort: 'newest' } })

   - dev:  requests go to /api/... and Vite proxies them to localhost:8000
           (see vite.config.js), so there is no CORS setup to worry about
   - prod: set VITE_API_URL=https://your-api-host at build time
   - every request carries "Authorization: Bearer <token>" when logged in
   - a 401 on any call (token expired / revoked) logs the user out
   ========================================================================== */

import axios from 'axios'
import { clearSession, getToken } from './session.js'

const API_ORIGIN = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

const api = axios.create({
  baseURL: `${API_ORIGIN}/api`,
  timeout: 30000, // the AI draft can take a few seconds; anything slower is a real problem
})

api.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

/* AuthContext registers what "logged out" means for the UI (clear state +
   go to /login). Kept as a callback so this file doesn't import React. */
let onUnauthorized = null
export function setUnauthorizedHandler(fn) {
  onUnauthorized = fn
}

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    // a wrong password on the login form is also a 401, but that must NOT log anyone out
    const isLoginCall = error.config?.url?.startsWith('/auth/login')
    if (status === 401 && !isLoginCall && getToken()) {
      clearSession()
      onUnauthorized?.()
    }
    return Promise.reject(error)
  }
)

/* FastAPI errors come in two shapes:
     { detail: "Wrong email or password." }                    <- our own messages
     { detail: [{ loc: ["body","email"], msg: "..." }, ...] }   <- 422 validation
   This turns either one (or a network failure) into one readable sentence. */
export function apiError(error, fallback = 'Something went wrong. Please try again.') {
  if (!error?.response) {
    if (error?.code === 'ECONNABORTED') return 'The server took too long to answer. Please try again.'
    return "Can't reach the server. Check your connection and try again."
  }
  const detail = error.response.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    return detail
      .map((d) => {
        const field = d.loc?.[d.loc.length - 1]
        const msg = String(d.msg ?? '').replace(/^Value error, /, '')
        return typeof field === 'string' && field !== 'body' ? `${humanize(field)}: ${msg}` : msg
      })
      .join(' ')
  }
  return fallback
}

// "businessType" -> "Business type"
function humanize(field) {
  const words = field.replace(/([A-Z])/g, ' $1').toLowerCase().trim()
  return words.charAt(0).toUpperCase() + words.slice(1)
}

/* Photo URLs from the API look like "/uploads/abc.jpg". In dev the Vite proxy
   serves them; in prod they live on the API host, so prefix its origin. */
export function mediaUrl(path) {
  if (!path) return null
  return /^https?:\/\//.test(path) ? path : `${API_ORIGIN}${path}`
}

export default api
