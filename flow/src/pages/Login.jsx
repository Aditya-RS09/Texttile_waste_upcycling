import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { homeFor, useAuth } from '../context/AuthContext.jsx'
import { apiError } from '../api/client.js'
import { DEMO_HINTS } from '../demoAccounts.js'
import useApi from '../hooks/useApi.js'
import { kg, number, rupeesShort } from '../lib/format.js'
import GlassButton from '../components/GlassButton.jsx'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  // set by AuthContext when a 401 kicked the user out (expired / invalid token)
  const sessionExpired = useLocation().state?.expired === true
  // the three "proof" numbers, live from GET /public/stats (no login needed)
  const stats = useApi('/public/stats').data

  // 1. what the user has typed. `remember` = "Keep me logged in" (localStorage vs sessionStorage)
  const [form, setForm] = useState({ email: '', password: '', remember: true })
  // 2. what is wrong with it
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [busy, setBusy] = useState(false)
  const [showPassword, setShowPassword] = useState(false)

  // one handler updates whichever field was typed in
  function handleChange(e) {
    const { name, value, type, checked } = e.target
    setForm((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }))
    setErrors((prev) => ({ ...prev, [name]: '' }))   // clear that field's error
    setServerError('')
  }

  // 3. validation — returns true when the form is good
  function validate() {
    const next = {}
    if (!form.email.trim()) next.email = 'Email is required.'
    else if (!/^\S+@\S+\.\S+$/.test(form.email)) next.email = 'That does not look like an email.'

    if (!form.password) next.password = 'Password is required.'
    else if (form.password.length < 6) next.password = 'At least 6 characters.'

    setErrors(next)
    return Object.keys(next).length === 0
  }

  // 4. submit -> POST /api/auth/login (via AuthContext)
  async function handleSubmit(e) {
    e.preventDefault()               // stop the browser reloading the page
    if (!validate()) return

    setBusy(true)
    try {
      const user = await login(form.email.trim(), form.password, form.remember)
      // send each role to its own dashboard
      navigate(homeFor(user.role), { replace: true })
    } catch (err) {
      setServerError(apiError(err))  // e.g. "Wrong email or password."
      setBusy(false)
    }
  }

  // clicking a demo chip fills the form for you
  function useDemo(hint) {
    setForm((prev) => ({ ...prev, email: hint.email, password: hint.password }))
    setErrors({})
    setServerError('')
  }

  return (
    <div className="mesh auth">
      {/* the third blurred blob (the other two come from CSS ::before/::after) */}
      <div className="mesh-blob" />

      {/* ================= LEFT: the pitch ================= */}
      <section className="auth-pitch">
        <div className="brand">
          <span className="brand-name" style={{ color: '#fff' }}>REWEAVE</span>
          <span className="brand-rule" style={{ background: 'rgba(255,255,255,.2)' }} />
          <span className="brand-tag" style={{ color: 'rgba(255,255,255,.55)' }}>
            Textile waste upcycling network
          </span>
        </div>

        <div className="mt-6">
          <span className="eyebrow eyebrow--light">For small garment units in India</span>
        </div>

        <h1>One photo. Your leftover fabric becomes a priced listing.</h1>

        <p>
          Post scrap with a single photograph. AI writes the description, the tags
          and the price, then matches it to bag makers, toy makers and artisans
          who actually want it.
        </p>

        <div className="auth-proof" aria-live="polite">
          <div>
            <div className="auth-proof-value">{stats ? kg(stats.wasteSavedKg) : '…'}</div>
            <div className="auth-proof-label">Waste saved</div>
          </div>
          <div>
            <div className="auth-proof-value">{stats ? rupeesShort(stats.earnedByFactoriesRupees) : '…'}</div>
            <div className="auth-proof-label">Earned by factories</div>
          </div>
          <div>
            <div className="auth-proof-value">{stats ? number(stats.liveListings) : '…'}</div>
            <div className="auth-proof-label">Live listings</div>
          </div>
        </div>
      </section>

      {/* ================= RIGHT: the glass form ================= */}
      <section className="auth-form">
        <form className="glass-card" onSubmit={handleSubmit} noValidate>
          <h2>Log in</h2>
          <p className="text-sm mt-2" style={{ color: 'rgba(255,255,255,.65)' }}>
            Welcome back. Pick up where you left off.
          </p>

          {/* shown when a 401 sent the user back here */}
          {sessionExpired && !serverError && (
            <div className="auth-notice mt-4" role="status">
              Your session ended. Please log in again.
            </div>
          )}

          {/* a red strip appears here if the server says no (wrong password, offline, ...) */}
          {serverError && (
            <div className="auth-notice auth-notice--error mt-4" role="alert">
              {serverError}
            </div>
          )}

          {/* ---- email ---- */}
          <div className="field mt-5">
            <label className="label" htmlFor="email">Email address</label>
            <input
              id="email"
              name="email"
              type="email"
              className={'input' + (errors.email ? ' input--error' : '')}
              placeholder="you@company.in"
              value={form.email}
              onChange={handleChange}
              autoComplete="email"
              aria-invalid={Boolean(errors.email)}
              aria-describedby={errors.email ? 'email-error' : undefined}
            />
            {errors.email && <span className="error" id="email-error">{errors.email}</span>}
          </div>

          {/* ---- password ---- */}
          <div className="field">
            <div className="row-between">
              <label className="label" htmlFor="password">Password</label>
              <button
                type="button"
                onClick={() => setShowPassword((s) => !s)}
                className="label"
                style={{ background: 'none', border: 0, color: 'rgba(255,255,255,.75)' }}
                aria-controls="password"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? 'Hide' : 'Show'}
              </button>
            </div>
            <input
              id="password"
              name="password"
              type={showPassword ? 'text' : 'password'}
              className={'input' + (errors.password ? ' input--error' : '')}
              placeholder="••••••••"
              value={form.password}
              onChange={handleChange}
              autoComplete="current-password"
              aria-invalid={Boolean(errors.password)}
              aria-describedby={errors.password ? 'password-error' : undefined}
            />
            {errors.password && <span className="error" id="password-error">{errors.password}</span>}
          </div>

          <div className="row-between" style={{ marginBottom: 'var(--s5)' }}>
            {/* ticked = stay logged in after closing the browser (localStorage);
                unticked = this browser session only (sessionStorage) */}
            <label className="check" style={{ color: 'rgba(255,255,255,.8)' }}>
              <input type="checkbox" name="remember" checked={form.remember} onChange={handleChange} />
              Keep me logged in
            </label>
            <Link to="/forgot-password" className="text-xs" style={{ color: 'rgba(255,255,255,.75)', textDecoration: 'underline' }}>
              Forgot password?
            </Link>
          </div>

          {/* ---- the liquid glass submit button ---- */}
          <GlassButton variant="primary" size="lg" block type="submit" disabled={busy}>
            {busy ? 'Checking…' : 'Log in'}
          </GlassButton>

          <p className="text-sm text-center mt-5" style={{ color: 'rgba(255,255,255,.7)' }}>
            New here?{' '}
            <Link to="/signup" style={{ color: '#fff', fontWeight: 600, textDecoration: 'underline' }}>
              Create an account
            </Link>
          </p>

          {/* ---- demo accounts, so the examiner can log in instantly ---- */}
          <div className="divider" style={{ background: 'rgba(255,255,255,.14)' }} />
          <span className="label">Demo accounts — click to fill</span>
          <div className="col mt-3">
            {DEMO_HINTS.map((hint) => (
              <button
                type="button"
                key={hint.email}
                className="demo-chip"
                onClick={() => useDemo(hint)}
              >
                <span>
                  <strong>{hint.label}</strong>
                  <br />
                  <span style={{ opacity: 0.7 }}>{hint.email}</span>
                </span>
                <span style={{ opacity: 0.7 }}>{hint.password}</span>
              </button>
            ))}
          </div>
        </form>
      </section>
    </div>
  )
}
