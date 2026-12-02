import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import api, { apiError } from '../api/client.js'
import useApi from '../hooks/useApi.js'
import { useToast } from '../components/Toast.jsx'
import GlassButton from '../components/GlassButton.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import StateView from '../components/StateView.jsx'
import Badge from '../components/Badge.jsx'
import { DASH, date } from '../lib/format.js'

/* ==========================================================================
   AdminUnits.jsx  —  VERIFY GARMENT UNITS  (/admin/units?verified=&q=)
   --------------------------------------------------------------------------
   GET /admin/units lists sellers (unverified first) with what's needed to
   verify them. "Verify" -> PATCH /admin/users/{id}/verify {verified:true};
   the unit is notified and the badge shows on its lots everywhere.
   The search box filters the loaded list (max 200 units) by name, e-mail,
   city or GST; the top-bar search lands here with ?q=.
   ========================================================================== */
const TABS = [
  { value: '', label: 'All units' },
  { value: 'false', label: 'Not verified' },
  { value: 'true', label: 'Verified' },
]

export default function AdminUnits() {
  const toast = useToast()
  const [params, setParams] = useSearchParams()
  const verified = params.get('verified') ?? ''
  const q = (params.get('q') ?? '').trim().toLowerCase()
  const { data, error, loading, reload, setData } = useApi('/admin/units', { verified: verified || undefined })
  const [unverify, setUnverify] = useState(null)
  const [busyId, setBusyId] = useState(null)

  function setParam(key, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next)
  }

  async function setBadge(unit, value) {
    setBusyId(unit.id)
    try {
      const { data: updated } = await api.patch(`/admin/users/${unit.id}/verify`, { verified: value })
      setData((list) => list.map((u) => (u.id === updated.id ? updated : u)))
      toast.success(value ? `${updated.name} is now a verified unit.` : `Badge removed from ${updated.name}.`)
      setUnverify(null)
    } catch (err) {
      toast.error(apiError(err))
    } finally {
      setBusyId(null)
    }
  }

  const shown = (data ?? []).filter((u) =>
    !q || [u.name, u.email, u.city, u.state, u.gst, u.contactPerson].some((v) => v?.toLowerCase().includes(q)))

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Admin · units</span>
          <h2>Garment units</h2>
          <p className="text-sm text-muted">Check the GST number and pickup address, then verify. Buyers see the badge on every lot.</p>
        </div>
        <form role="search" className="filters-search" onSubmit={(e) => { e.preventDefault(); setParam('q', new FormData(e.target).get('q').trim()) }}>
          <label className="sr-only" htmlFor="units-q">Search units</label>
          <input id="units-q" name="q" className="input" type="search" placeholder="Name, city, GST…" defaultValue={params.get('q') ?? ''} key={params.get('q')} />
          <button type="submit" className="btn">Search</button>
        </form>
      </div>

      <div className="tabs tabs--scroll" role="tablist" aria-label="Filter units">
        {TABS.map((t) => (
          <button key={t.value} type="button" role="tab" aria-selected={verified === t.value}
            className={'tab' + (verified === t.value ? ' active' : '')} onClick={() => setParam('verified', t.value)}>
            {t.label}
          </button>
        ))}
      </div>

      {loading && !data ? (
        <StateView status="loading" rows={5} />
      ) : error ? (
        <StateView status="error" message={error} onAction={reload} />
      ) : shown.length === 0 ? (
        <StateView status="empty" icon="🏭" title={q ? 'No units match that search' : 'No units here'}
          message={q ? 'Try a name, city or GST number.' : 'Units appear here as soon as they sign up.'}
          actionLabel={q ? 'Clear search' : undefined} onAction={q ? () => setParam('q', '') : undefined} />
      ) : (
        <div className="grid-2">
          {shown.map((u) => (
            <article key={u.id} className="card unit">
              <div className="row-between wrap">
                <div>
                  <h4>{u.name}</h4>
                  <div className="text-xs text-muted">{u.businessType ?? DASH} · joined {date(u.joinedOn)}</div>
                </div>
                {u.verified ? <Badge tone="ok" dot>Verified</Badge> : u.readyToVerify ? <Badge tone="warn" dot>Ready to verify</Badge> : <Badge>Details missing</Badge>}
              </div>
              <dl className="contact mt-4 unit-facts">
                <div><dt>Contact</dt><dd>{u.contactPerson ?? DASH} · {u.phone}</dd></div>
                <div><dt>E-mail</dt><dd>{u.email}</dd></div>
                <div><dt>Location</dt><dd>{[u.city, u.state].filter(Boolean).join(', ')}</dd></div>
                <div><dt>GSTIN</dt><dd className={u.gst ? 'mono' : 'text-muted'}>{u.gst ?? 'not added'}</dd></div>
                <div className="span-all"><dt>Pickup address</dt><dd className={u.pickupAddress ? '' : 'text-muted'}>{u.pickupAddress ?? 'not added'}</dd></div>
              </dl>
              <div className="row-between wrap mt-4">
                <span className="text-xs text-muted">{u.listings} lots · {u.liveListings} live · {u.ordersSold} sold</span>
                {u.verified ? (
                  <button type="button" className="btn btn--sm" onClick={() => setUnverify(u)} disabled={busyId === u.id}>Remove badge</button>
                ) : (
                  <GlassButton variant="primary" size="sm" onClick={() => setBadge(u, true)} disabled={busyId === u.id}
                    title={u.readyToVerify ? undefined : 'GST or pickup address is missing; verify only if you checked them another way'}>
                    {busyId === u.id ? 'Verifying…' : 'Verify unit'}
                  </GlassButton>
                )}
              </div>
            </article>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(unverify)}
        title={unverify ? `Remove ${unverify.name}'s badge?` : ''}
        message="Buyers will no longer see “Verified unit” on its lots. You can verify it again later."
        confirmLabel="Remove badge"
        danger
        busy={Boolean(busyId)}
        onConfirm={() => setBadge(unverify, false)}
        onCancel={() => setUnverify(null)}
      />
    </>
  )
}
