import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'

import api, { apiError } from '../api/client.js'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../components/Toast.jsx'
import GlassButton from '../components/GlassButton.jsx'
import TagInput from '../components/TagInput.jsx'

/* ==========================================================================
   Settings.jsx  —  YOUR PROFILE  (/seller/settings, /buyer/settings)
   --------------------------------------------------------------------------
   PATCH /users/me with only the fields that changed. The answer is the
   updated user (with a new profileScore / profileMissing), which replaces
   the one in AuthContext, so the dashboard's "Profile strength" updates
   immediately.
   - sellers: GST + pickup address are what the admin checks before giving
     the "Verified unit" badge
   - buyers:  interests drive "Matched for you" (#interests is linked from
     the dashboard's "Match preferences")
   ========================================================================== */

const GST = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/  // same rule as the API (routers/users.py)
const PHONE = /^[0-9+\s-]{10,15}$/
const STATES = ['Andhra Pradesh', 'Delhi', 'Gujarat', 'Haryana', 'Karnataka', 'Kerala', 'Madhya Pradesh', 'Maharashtra',
  'Punjab', 'Rajasthan', 'Tamil Nadu', 'Telangana', 'Uttar Pradesh', 'West Bengal']
const INTEREST_IDEAS = ['cotton', 'denim', 'jersey', 'linen', 'silk', 'canvas', 'pastel', 'heavy', 'light', 'medium weight']

function fromUser(u) {
  return {
    name: u.name ?? '', contactPerson: u.contactPerson ?? '', phone: u.phone ?? '', city: u.city ?? '',
    state: u.state ?? '', businessType: u.businessType ?? '', gst: u.gst ?? '', pickupAddress: u.pickupAddress ?? '',
    interests: u.interests ?? [],
  }
}

export default function Settings({ role }) {
  const { user, replaceUser } = useAuth()
  const toast = useToast()
  const { hash } = useLocation()
  const [form, setForm] = useState(() => fromUser(user))
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState(false)
  const [serverError, setServerError] = useState('')

  // "Match preferences" links to #interests: bring that section into view
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }, [hash])

  const set = (key) => (e) => {
    setForm((f) => ({ ...f, [key]: e.target.value }))
    setErrors((errs) => ({ ...errs, [key]: '' }))
  }

  function validate() {
    const e = {}
    if (!form.name.trim()) e.name = 'Required.'
    if (!form.city.trim()) e.city = 'Required.'
    if (!form.businessType.trim()) e.businessType = 'Required.'
    if (!PHONE.test(form.phone.trim())) e.phone = 'Use 10–15 digits (spaces, + and - are fine).'
    if (form.gst.trim() && !GST.test(form.gst.trim().toUpperCase())) e.gst = 'A GSTIN has 15 characters, e.g. 33AACCG1234F1Z5.'
    setErrors(e)
    return Object.keys(e).length === 0
  }

  async function save(e) {
    e.preventDefault()
    if (!validate()) return
    const before = fromUser(user)
    const changes = {}
    for (const [k, v] of Object.entries(form)) {
      const value = typeof v === 'string' ? (k === 'gst' ? v.trim().toUpperCase() : v.trim()) : v
      if (JSON.stringify(value) !== JSON.stringify(before[k])) changes[k] = value // "" clears an optional field
    }
    if (Object.keys(changes).length === 0) {
      toast.show('Nothing changed.')
      return
    }
    setBusy(true)
    setServerError('')
    try {
      const { data } = await api.patch('/users/me', changes)
      replaceUser(data)
      setForm(fromUser(data))
      toast.success(`Profile saved · ${data.profileScore}% complete`)
    } catch (err) {
      setServerError(apiError(err))
    } finally {
      setBusy(false)
    }
  }

  function field(name, labelText, input, hint) {
    return (
      <div className="field">
        <label className="label" htmlFor={`st-${name}`}>{labelText}</label>
        {input}
        {errors[name] ? <span className="error" id={`st-${name}-error`}>{errors[name]}</span> : hint && <span className="hint">{hint}</span>}
      </div>
    )
  }
  const props = (name) => ({
    id: `st-${name}`, className: 'input' + (errors[name] ? ' input--error' : ''), value: form[name], onChange: set(name),
    'aria-invalid': Boolean(errors[name]), 'aria-describedby': errors[name] ? `st-${name}-error` : undefined,
  })

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Settings</span>
          <h2>Your profile</h2>
          <p className="text-sm text-muted">{user.email} · joined {user.joinedOn}</p>
        </div>
      </div>

      <div className="dash-split">
        <form className="col" style={{ gap: 'var(--s5)' }} onSubmit={save} noValidate>
          {serverError && <div className="notice notice--bad" role="alert">{serverError}</div>}

          <section className="card">
            <h4 className="card-title mb-4">{role === 'seller' ? 'Your unit' : 'You'}</h4>
            <div className="form-grid form-grid--2">
              {field('name', role === 'seller' ? 'Unit name' : 'Name or brand', <input {...props('name')} maxLength={120} />)}
              {field('contactPerson', 'Contact person', <input {...props('contactPerson')} maxLength={120} />)}
              {field('phone', 'Phone', <input {...props('phone')} type="tel" inputMode="tel" maxLength={15} />,
                role === 'seller' ? 'Shared with a buyer only after they pay.' : 'Shared with the unit only after you pay.')}
              {field('businessType', role === 'seller' ? 'Type of unit' : 'What you make', <input {...props('businessType')} maxLength={120} />)}
              {field('city', 'City', <input {...props('city')} maxLength={120} />)}
              {field('state', 'State', <><input {...props('state')} list="st-states" maxLength={60} /><datalist id="st-states">{STATES.map((s) => <option key={s} value={s} />)}</datalist></>,
                'Same-state buyers are matched first.')}
            </div>
          </section>

          {role === 'seller' && (
            <section className="card">
              <h4 className="card-title">Verification</h4>
              <p className="text-xs text-muted mb-4">The Reweave admin checks these before giving you the “Verified unit” badge buyers see.</p>
              <div className="form-grid form-grid--2">
                {field('gst', 'GST number (GSTIN)', <input {...props('gst')} maxLength={15} style={{ textTransform: 'uppercase' }} />, '15 characters, e.g. 33AACCG1234F1Z5')}
                <div className="field span-all">
                  <label className="label" htmlFor="st-pickupAddress">Pickup address</label>
                  <textarea {...props('pickupAddress')} className="textarea" rows={3} maxLength={500} />
                  <span className="hint">Where the delivery partner collects sold lots. Shared with the buyer after payment.</span>
                </div>
              </div>
            </section>
          )}

          <section className="card" id="interests">
            <h4 className="card-title">{role === 'buyer' ? 'Match preferences' : 'Fabric interests'}</h4>
            <p className="text-xs text-muted mb-4">
              {role === 'buyer'
                ? 'Fibres, colours and weights you want. New lots that match these are shown first and you get a notification.'
                : 'Optional: what your unit usually works with.'}
            </p>
            <TagInput id="st-interests" value={form.interests} onChange={(v) => setForm((f) => ({ ...f, interests: v }))} placeholder="e.g. denim — press Enter" />
            <div className="chips mt-3">
              {INTEREST_IDEAS.filter((t) => !form.interests.includes(t)).slice(0, 8).map((t) => (
                <button type="button" key={t} className="chip chip--add" onClick={() => setForm((f) => ({ ...f, interests: [...f.interests, t].slice(0, 12) }))}>
                  + {t}
                </button>
              ))}
            </div>
          </section>

          <div className="form-actions" style={{ borderTop: 0, paddingTop: 0 }}>
            <button type="button" className="btn" onClick={() => { setForm(fromUser(user)); setErrors({}) }} disabled={busy}>Undo changes</button>
            <GlassButton variant="primary" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Save profile'}</GlassButton>
          </div>
        </form>

        <aside className="col" style={{ gap: 'var(--s5)' }}>
          <div className="card">
            <div className="row-between mb-3">
              <h4 className="card-title">Profile strength</h4>
              <span style={{ fontWeight: 700 }}>{user.profileScore}%</span>
            </div>
            <div className="progress"><div className="progress-fill progress-fill--ok" style={{ width: `${user.profileScore}%` }} /></div>
            {user.profileMissing?.length ? (
              <>
                <p className="text-xs text-muted mt-3">Still missing:</p>
                <ul className="col mt-2" style={{ gap: 4 }}>
                  {user.profileMissing.map((m) => <li key={m} className="text-sm">○ {m}</li>)}
                </ul>
              </>
            ) : (
              <p className="text-xs text-muted mt-3">Complete. {role === 'seller' ? 'Complete units rank higher in buyer search.' : 'Your matches use everything above.'}</p>
            )}
          </div>
          <div className="card">
            <h4 className="card-title mb-2">Account</h4>
            <p className="text-sm text-muted">E-mail: {user.email}</p>
            <p className="text-sm text-muted">Status: {user.verified ? 'Verified' : 'Not verified yet'}</p>
            <p className="text-xs text-muted mt-3">To change your e-mail or password, contact the Reweave admin (no e-mail service in this version).</p>
          </div>
        </aside>
      </div>
    </>
  )
}
