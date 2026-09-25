/* ==========================================================================
   Login.jsx  —  THE LOGIN SCREEN   (Module 1: Login)
   --------------------------------------------------------------------------
   Layout:
        LEFT   the pitch — brand, headline, the three proof numbers
        RIGHT  a LIQUID GLASS card holding the form

   The whole page is a .mesh: a dark background with 3 big blurred colour
   blobs drifting behind everything. Those blobs are what the glass refracts —
   without them the "glass" would look like a plain grey box.

   Form logic in 4 steps:
     1. `form`   state holds what is typed
     2. `errors` state holds validation messages
     3. validate() checks the fields and fills `errors`
     4. on submit -> login() from AuthContext -> navigate to the right dashboard
   ========================================================================== */

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { DEMO_HINTS } from '../data/users.js'
import GlassButton from '../components/GlassButton.jsx'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()

  // 1. what the user has typed
  const [form, setForm] = useState({ email: '', password: '' })
  // 2. what is wrong with it
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [busy, setBusy] = useState(false)
  const [showPassword, setShowPassword] = useState(false)

  // one handler updates whichever field was typed in
  function handleChange(e) {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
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

  // 4. submit
  function handleSubmit(e) {
    e.preventDefault()               // stop the browser reloading the page
    if (!validate()) return

    setBusy(true)
    // setTimeout fakes the network delay you will get from FastAPI later
    setTimeout(() => {
      const res = login(form.email, form.password)
      setBusy(false)

      if (!res.ok) {
        setServerError(res.message)
        return
      }
      // send each role to its own dashboard
      navigate(res.user.role === 'buyer' ? '/buyer' : '/seller', { replace: true })
    }, 600)
  }

  // clicking a demo chip fills the form for you
  function useDemo(hint) {
    setForm({ email: hint.email, password: hint.password })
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

        <div className="auth-proof">
          <div>
            <div className="auth-proof-value">1,240 kg</div>
            <div className="auth-proof-label">Waste saved</div>
          </div>
          <div>
            <div className="auth-proof-value">₹1.86 L</div>
            <div className="auth-proof-label">Earned by factories</div>
          </div>
          <div>
            <div className="auth-proof-value">342</div>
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

          {/* a red strip appears here if the email/password combo is wrong */}
          {serverError && (
            <div
              className="mt-4"
              style={{
                background: 'rgba(192,54,43,.28)',
                border: '1px solid rgba(255,158,147,.4)',
                borderRadius: 'var(--r-sm)',
                padding: '10px 14px',
                fontSize: 13,
              }}
            >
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
            />
            {errors.email && <span className="error">{errors.email}</span>}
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
            />
            {errors.password && <span className="error">{errors.password}</span>}
          </div>

          <div className="row-between" style={{ marginBottom: 'var(--s5)' }}>
            <label className="check" style={{ color: 'rgba(255,255,255,.8)' }}>
              <input type="checkbox" defaultChecked />
              Keep me logged in
            </label>
            <span className="text-xs" style={{ color: 'rgba(255,255,255,.6)' }}>
              Forgot password?
            </span>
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
