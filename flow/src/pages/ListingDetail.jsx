import { useNavigate, useParams } from 'react-router-dom'

import { mediaUrl } from '../api/client.js'
import PhotoImage from '../components/PhotoImage.jsx'
import useApi from '../hooks/useApi.js'
import useCheckout from '../components/Checkout.jsx'
import GlassButton from '../components/GlassButton.jsx'
import SaveButton from '../components/SaveButton.jsx'
import StateView from '../components/StateView.jsx'
import Badge from '../components/Badge.jsx'
import { DASH, date, kg, rupees } from '../lib/format.js'
import { GRADE_HINT, LISTING_STATUS, label } from '../lib/labels.js'

/* ==========================================================================
   ListingDetail.jsx  —  ONE LOT, FROM THE BUYER'S SIDE  (/buyer/listings/:id)
   --------------------------------------------------------------------------
   GET /listings/{id} (counts a view). ♡ save, and "Buy for ₹X", which runs
   the checkout in components/Checkout.jsx. After paying, or when someone
   else got there first (409), the lot is re-read so its status is true.
   ========================================================================== */

export default function ListingDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { data: lot, error, loading, reload, setData } = useApi(`/listings/${id}`)
  const checkout = useCheckout({ onPaid: reload, onSold: reload, onCancelled: reload })

  if (loading && !lot) return <StateView status="loading" rows={6} label="Loading the lot…" />
  if (error) {
    return <StateView status="error" message={error} onAction={() => navigate('/buyer/browse')} actionLabel="Back to browsing" />
  }

  const status = label(LISTING_STATUS, lot.status)
  const back = () => (window.history.length > 1 ? navigate(-1) : navigate('/buyer/browse'))

  const facts = [
    ['Fibre', lot.fibre],
    ['Weave / knit', lot.weave],
    ['Colour', lot.colour],
    ['Weight', kg(lot.weightKg)],
    ['Fabric weight', lot.weightClass],
    ['GSM', lot.gsm],
    ['Quality', lot.qualityGrade ? `Grade ${lot.qualityGrade} · ${lot.qualityNote || GRADE_HINT[lot.qualityGrade]}` : null],
    ['Posted', date(lot.postedOn)],
  ]

  return (
    <>
      <button type="button" className="btn btn--link mb-4" onClick={back}>← Back</button>

      <div className="detail">
        {/* ---------- left: the photo ---------- */}
        <div className="detail-photo" style={{ background: lot.swatch ?? 'var(--line)' }}>
          <PhotoImage src={mediaUrl(lot.photoUrl)} fallbackSrc={mediaUrl(lot.thumbUrl)} alt={`Photo of ${lot.title}`}
            placeholder={<span className="detail-photo-note">Photo unavailable</span>} />
        </div>

        {/* ---------- right: what it is and what it costs ---------- */}
        <div className="col" style={{ gap: 'var(--s4)' }}>
          <div className="row wrap">
            <Badge tone={status.tone} dot>{status.text}</Badge>
            <span className="text-xs text-muted">{lot.code} · {lot.views} views · {lot.saves} saves</span>
          </div>
          <h2>{lot.title}</h2>

          <div className="card detail-buy">
            <div className="row-between wrap">
              <div>
                <div className="detail-price">{rupees(lot.totalPrice)}</div>
                <div className="text-sm text-muted">{kg(lot.weightKg)} at {rupees(lot.pricePerKg, { decimals: true })}/kg · whole lot</div>
              </div>
              <SaveButton
                listing={lot}
                withLabel
                onChange={({ saved, saves }) => setData((l) => ({ ...l, isSaved: saved, saves }))}
              />
            </div>

            {lot.status === 'live' && (
              <GlassButton variant="primary" size="lg" block className="mt-4" onClick={() => checkout.buy(lot.id)}
                disabled={checkout.stage !== 'idle'}>
                Buy for {rupees(lot.totalPrice)}
              </GlassButton>
            )}
            {lot.status === 'reserved' && (
              <div className="notice notice--warn mt-4">
                Someone is paying for this lot right now. If they don't finish within 15 minutes it goes back on sale.
                <div className="mt-2">
                  <button type="button" className="btn btn--link" onClick={() => checkout.buy(lot.id)}>
                    Was that you? Resume your payment
                  </button>
                </div>
              </div>
            )}
            {lot.status === 'sold' && <div className="notice mt-4">This lot has been sold.</div>}
            <p className="text-xs text-muted mt-3">Pay online with UPI or card. Reweave arranges the pickup and the delivery.</p>
          </div>

          <p className="detail-desc">{lot.description}</p>

          <dl className="facts">
            {facts.map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v ?? DASH}</dd>
              </div>
            ))}
          </dl>

          {lot.goodFor?.length > 0 && (
            <div>
              <span className="label">Good for</span>
              <div className="chips mt-2">{lot.goodFor.map((t) => <span className="chip" key={t}>{t}</span>)}</div>
            </div>
          )}
          {lot.tags?.length > 0 && (
            <div>
              <span className="label">Tags</span>
              <div className="chips mt-2">{lot.tags.map((t) => <span className="chip chip--quiet" key={t}>{t}</span>)}</div>
            </div>
          )}

          <div className="card card--pad-sm">
            <div className="row">
              <div className="avatar avatar--dark" aria-hidden="true">{lot.factory.name.slice(0, 2).toUpperCase()}</div>
              <div className="grow">
                <strong>{lot.factory.name}</strong>
                {lot.factory.verified && <> <Badge tone="ok" dot>Verified unit</Badge></>}
                <div className="text-xs text-muted">{[lot.factory.city, lot.factory.state].filter(Boolean).join(', ')}</div>
              </div>
            </div>
            <p className="text-xs text-muted mt-3">The unit's phone and pickup address are shared with you once you've paid.</p>
          </div>
        </div>
      </div>

      {checkout.dialog}
    </>
  )
}
