/* ==========================================================================
   Signup.jsx  —  THE SIGN-UP SCREEN   (Module 1: Login)
   --------------------------------------------------------------------------
   Same glass layout as Login, but the form runs in TWO STEPS so it never
   feels long:

     STEP 1  "Who are you?"   -> pick Garment unit (seller) or Buyer
     STEP 2  "Your details"   -> name, email, city, phone, password

   `step` state decides which half is on screen. That is the whole mechanic.
   The role picked in step 1 also changes the wording in step 2.
   ========================================================================== */

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import GlassButton from '../components/GlassButton.jsx'

/* The two account types, described in the user's own words. */
const ROLES = [
  {
    id: 'seller',
    icon: '🧵',
    title: 'I have leftover fabric',
    blurb: 'Garment unit, tailoring shop or textile mill. Post scrap with one photo and get paid.',
  },
  {
    id: 'buyer',
    icon: '🎒',
    title: 'I want to buy fabric',
    blurb: 'Bag maker, toy maker, artisan or student looking for usable off-cuts at a fair price.',
  },
]

/* Different business-type options depending on which side you are on. */
const BUSINESS_TYPES = {
  seller: ['Knitwear unit', 'Woven garment unit', 'Tailoring shop', 'Textile mill', 'Other'],
  buyer: ['Bag maker', 'Toy maker', 'Artisan / craft studio', 'Student', 'Home decor brand', 'Other'],
}

export default function Signup() {
  const { signup } = useAuth()
  const navigate = useNavigate()

  const [step, setStep] = useState(1)          // 1 = pick role, 2 = fill details
  const [busy, setBusy] = useState(false)
  const [serverError, setServerError] = useState('')
  const [errors, setErrors] = useState({})

  const [form, setForm] = useState({
    role: '',
    name: '',
    email: '',
    city: '',
    phone: '',
    businessType: '',
    password: '',
    confirm: '',
    agree: false,
  })

  function handleChange(e) {
    const { name, value, type, checked } = e.target
    setForm((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }))
    setErrors((prev) => ({ ...prev, [name]: '' }))
    setServerError('')
  }

  function pickRole(roleId) {
    // choosing a role also resets the business type, since the options differ
    setForm((prev) => ({ ...prev, role: roleId, businessType: '' }))
  }

  /* ---------- validation for step 2 ---------- */
  function validate() {
    const next = {}
    if (!form.name.trim()) next.name = 'Required.'
    if (!form.email.trim()) next.email = 'Required.'
    else if (!/^\S+@\S+\.\S+$/.test(form.email)) next.email = 'Enter a valid email.'
    if (!form.city.trim()) next.city = 'Required.'
    if (!/^[0-9+\s-]{10,15}$/.test(form.phone.trim())) next.phone = 'Enter a valid phone number.'
    if (!form.businessType) next.businessType = 'Pick one.'
    if (form.password.length < 6) next.password = 'At least 6 characters.'
    if (form.password !== form.confirm) next.confirm = 'Passwords do not match.'
    if (!form.agree) next.agree = 'Please accept the terms.'

    setErrors(next)
    return Object.keys(next).length === 0
  }

  function handleSubmit(e) {
    e.preventDefault()
    if (!validate()) return

    setBusy(true)
    setTimeout(() => {
      const res = signup(form)
      setBusy(false)
      if (!res.ok) return setServerError(res.message)
      navigate(res.user.role === 'buyer' ? '/buyer' : '/seller', { replace: true })
    }, 700)
  }

  return (
    <div className="mesh auth">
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
          <span className="eyebrow eyebrow--light">Free to join · No listing fee</span>
        </div>

        <h1>Fabric that used to be waste. Now it has a buyer.</h1>

        {/* the "with our app" list straight from the project brief */}
        <ul className="mt-6 col" style={{ gap: 'var(--s3)' }}>
          {[
            'One photo puts the fabric online',
            'AI writes the description automatically',
            'A real buyer pays for it online',
            'It is picked up and delivered',
            'Waste saved and money earned are measured',
          ].map((line) => (
            <li key={line} className="row" style={{ color: 'rgba(255,255,255,.82)' }}>
              <span style={{ color: '#7FD1A6' }}>✓</span>
              <span>{line}</span>
            </li>
          ))}
        </ul>
      </section>

      {/* ================= RIGHT: the glass form ================= */}
      <section className="auth-form">
        <form className="glass-card" onSubmit={handleSubmit} noValidate>
          {/* --- step counter --- */}
          <div className="row-between mb-4">
            <span className="label">Step {step} of 2</span>
            <div className="row" style={{ gap: 6 }}>
              <span style={{ width: 26, height: 4, borderRadius: 9, background: '#fff' }} />
              <span
                style={{
                  width: 26, height: 4, borderRadius: 9,
                  background: step === 2 ? '#fff' : 'rgba(255,255,255,.25)',
                }}
              />
            </div>
          </div>

          {serverError && (
            <div
              className="mb-4"
              style={{
                background: 'rgba(192,54,43,.28)',
                border: '1px solid rgba(255,158,147,.4)',
                borderRadius: 'var(--r-sm)',
                padding: '10px 14px', fontSize: 13,
              }}
            >
              {serverError}
            </div>
          )}

          {/* ============ STEP 1 — pick your side ============ */}
          {step === 1 && (
            <>
              <h2>Create account</h2>
              <p className="text-sm mt-2" style={{ color: 'rgba(255,255,255,.65)' }}>
                Which side of the network are you on?
              </p>

              <div className="col mt-5" style={{ gap: 'var(--s3)' }}>
                {ROLES.map((r) => (
                  <button
                    type="button"
                    key={r.id}
                    onClick={() => pickRole(r.id)}
                    className={'choice' + (form.role === r.id ? ' selected' : '')}
                  >
                    <span className="choice-icon">{r.icon}</span>
                    <span>
                      <strong>{r.title}</strong>
                      <br />
                      <span className="text-xs" style={{ opacity: 0.78 }}>{r.blurb}</span>
                    </span>
                  </button>
                ))}
              </div>

              <div className="mt-5">
                <GlassButton
                  variant="primary"
                  size="lg"
                  block
                  type="button"
                  disabled={!form.role}
                  onClick={() => setStep(2)}
                >
                  Continue →
                </GlassButton>
              </div>

              <p className="text-sm text-center mt-5" style={{ color: 'rgba(255,255,255,.7)' }}>
                Already have an account?{' '}
                <Link to="/login" style={{ color: '#fff', fontWeight: 600, textDecoration: 'underline' }}>
                  Log in
                </Link>
              </p>
            </>
          )}

          {/* ============ STEP 2 — your details ============ */}
          {step === 2 && (
            <>
              <h2>{form.role === 'seller' ? 'About your unit' : 'About you'}</h2>
              <p className="text-sm mt-2" style={{ color: 'rgba(255,255,255,.65)' }}>
                We use this to match you with the right {form.role === 'seller' ? 'buyers' : 'fabric'}.
              </p>

              <div className="field mt-5">
                <label className="label" htmlFor="name">
                  {form.role === 'seller' ? 'Unit / business name' : 'Your name or brand'}
                </label>
                <input
                  id="name" name="name"
                  className={'input' + (errors.name ? ' input--error' : '')}
                  placeholder={form.role === 'seller' ? 'Gupta Garments' : 'Kalaa Bags'}
                  value={form.name} onChange={handleChange}
                />
                {errors.name && <span className="error">{errors.name}</span>}
              </div>

              <div className="field">
                <label className="label" htmlFor="email">Email address</label>
                <input
                  id="email" name="email" type="email"
                  className={'input' + (errors.email ? ' input--error' : '')}
                  placeholder="you@company.in"
                  value={form.email} onChange={handleChange}
                />
                {errors.email && <span className="error">{errors.email}</span>}
              </div>

              {/* two short fields sit side by side */}
              <div className="grid-2" style={{ gap: 'var(--s3)' }}>
                <div className="field">
                  <label className="label" htmlFor="city">City</label>
                  <input
                    id="city" name="city"
                    className={'input' + (errors.city ? ' input--error' : '')}
                    placeholder="Tiruppur"
                    value={form.city} onChange={handleChange}
                  />
                  {errors.city && <span className="error">{errors.city}</span>}
                </div>

                <div className="field">
                  <label className="label" htmlFor="phone">Phone</label>
                  <input
                    id="phone" name="phone"
                    className={'input' + (errors.phone ? ' input--error' : '')}
                    placeholder="98400 11223"
                    value={form.phone} onChange={handleChange}
                  />
                  {errors.phone && <span className="error">{errors.phone}</span>}
                </div>
              </div>

              <div className="field">
                <label className="label" htmlFor="businessType">
                  {form.role === 'seller' ? 'Type of unit' : 'What do you make?'}
                </label>
                <select
                  id="businessType" name="businessType"
                  className={'select' + (errors.businessType ? ' select--error' : '')}
                  value={form.businessType} onChange={handleChange}
                >
                  <option value="">Select…</option>
                  {BUSINESS_TYPES[form.role].map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
                {errors.businessType && <span className="error">{errors.businessType}</span>}
              </div>

              <div className="grid-2" style={{ gap: 'var(--s3)' }}>
                <div className="field">
                  <label className="label" htmlFor="password">Password</label>
                  <input
                    id="password" name="password" type="password"
                    className={'input' + (errors.password ? ' input--error' : '')}
                    placeholder="••••••••"
                    value={form.password} onChange={handleChange}
                  />
                  {errors.password && <span className="error">{errors.password}</span>}
                </div>

                <div className="field">
                  <label className="label" htmlFor="confirm">Confirm</label>
                  <input
                    id="confirm" name="confirm" type="password"
                    className={'input' + (errors.confirm ? ' input--error' : '')}
                    placeholder="••••••••"
                    value={form.confirm} onChange={handleChange}
                  />
                  {errors.confirm && <span className="error">{errors.confirm}</span>}
                </div>
              </div>

              <label className="check mb-4" style={{ color: 'rgba(255,255,255,.8)' }}>
                <input type="checkbox" name="agree" checked={form.agree} onChange={handleChange} />
                <span>
                  I agree to the terms and the pickup policy.
                  {errors.agree && <><br /><span className="error">{errors.agree}</span></>}
                </span>
              </label>

              {/* back + submit sit on one row */}
              <div className="row" style={{ gap: 'var(--s3)' }}>
                <GlassButton variant="clear" size="lg" type="button" onClick={() => setStep(1)}>
                  ← Back
                </GlassButton>
                <GlassButton variant="primary" size="lg" type="submit" disabled={busy} className="grow">
                  {busy ? 'Creating…' : 'Create account'}
                </GlassButton>
              </div>
            </>
          )}
        </form>
      </section>
    </div>
  )
}
