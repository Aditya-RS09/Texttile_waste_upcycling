import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import useApi from '../hooks/useApi.js'
import { SELLER_SUMMARY, SELLER_CHART, SELLER_ACTIVITY } from '../data/dashboard.js'
import { ORDERS, STATUS_LABELS, PAYMENT_LABELS } from '../data/orders.js'
import StateView from '../components/StateView.jsx'

import GlassButton from '../components/GlassButton.jsx'
import StatCard from '../components/StatCard.jsx'
import ListingCard from '../components/ListingCard.jsx'
import BarChart from '../components/BarChart.jsx'
import Badge from '../components/Badge.jsx'

export default function SellerDashboard() {
  const { user } = useAuth()
  const s = SELLER_SUMMARY

  // this unit's 3 newest lots, from the API (the other numbers go live in Phase 9)
  const recent = useApi('/listings/mine', { pageSize: 3 })
  const myOrders = ORDERS.filter((o) => o.factory.name === user.name)

  return (
    <>
      {/* ================= 1. HERO — the main call to action ================= */}
      <section className="mesh hero-card">
        <div className="mesh-blob" />
        <div className="row-between wrap" style={{ gap: 'var(--s5)' }}>
          <div>
            <span className="eyebrow eyebrow--light">Post in under 60 seconds</span>
            <h3 className="mt-3">One photo. AI writes the rest.</h3>
            <p className="text-sm mt-3" style={{ color: 'rgba(255,255,255,.7)', maxWidth: '46ch' }}>
              Photograph the scrap, add weight, fibre and colour. You get a full
              description, tags, a quality grade and a suggested price.
            </p>
          </div>

          <div className="row wrap">
            <GlassButton as="link" to="/seller/post" variant="primary" size="lg">📷 Post new scrap</GlassButton>
            <GlassButton as="link" to="/seller/listings" variant="clear" size="lg">View my listings</GlassButton>
          </div>
        </div>
      </section>

      {/* ================= page title ================= */}
      <div className="page-head">
        <div>
          <span className="eyebrow">Seller dashboard</span>
          <h2>Good morning, {user.name}</h2>
          <p className="text-sm text-muted">
            {user.businessType} · {user.city}
            {user.verified && <> · <Badge tone="ok" dot>Verified unit</Badge></>}
          </p>
        </div>
        <GlassButton variant="light">⤓ Download report</GlassButton>
      </div>

      {/* ================= 2. THE FOUR KPI TILES ================= */}
      <div className="grid-4">
        <StatCard icon="⚖" value={`${s.wasteSavedKg} kg`} label="Waste saved from landfill" delta="+22% this month" />
        <StatCard icon="₹" value={`₹${s.earnedRupees.toLocaleString('en-IN')}`} label="Total earned" delta="+₹18,400" />
        <StatCard icon="▤" value={s.liveListings} label="Live listings" delta="2 added this week" />
        <StatCard icon="🤖" value={`${s.aiKeptPercent}%`} label="AI descriptions kept as-is" delta="target 85%" />
      </div>

      {/* ================= 3 + 4. TWO COLUMNS ================= */}
      <div className="dash-split mt-5">

        {/* ---------- LEFT COLUMN ---------- */}
        <div className="col" style={{ gap: 'var(--s5)' }}>

          {/* fabric posted per month */}
          <div className="card">
            <div className="row-between mb-5">
              <div>
                <h4 className="card-title">Fabric posted</h4>
                <p className="text-xs text-muted">Kilograms listed each month</p>
              </div>
              <Badge tone="ok" dot>+23% vs Aug</Badge>
            </div>
            <BarChart data={SELLER_CHART} suffix=" kg" />
          </div>

          {/* my recent listings */}
          <div className="card card--flush">
            <div className="card-head">
              <h4 className="card-title">My recent listings</h4>
              <Link to="/seller/listings" className="btn btn--link">View all →</Link>
            </div>
            <div className="card-body">
              {recent.loading && !recent.data ? (
                <StateView status="loading" rows={2} />
              ) : recent.error ? (
                <StateView status="error" message={recent.error} onAction={recent.reload} />
              ) : recent.data.items.length === 0 ? (
                <StateView status="empty" icon="▤" title="No listings yet" message="Post your first lot in under a minute." />
              ) : (
                <div className="grid-3">
                  {recent.data.items.map((l) => {
                    const editable = l.status === 'draft' || l.status === 'live'
                    return (
                      <ListingCard
                        key={l.id}
                        listing={l}
                        to={editable ? `/seller/listings/${l.id}/edit` : undefined}
                        action={editable && <GlassButton as="link" to={`/seller/listings/${l.id}/edit`} variant="light" size="sm">Edit</GlassButton>}
                      />
                    )
                  })}
                </div>
              )}
            </div>
          </div>

          {/* orders received */}
          <div className="card card--flush">
            <div className="card-head">
              <h4 className="card-title">Orders received</h4>
              <Badge tone="warn">{s.ordersToPack} to pack</Badge>
            </div>
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>Order</th>
                    <th>Fabric</th>
                    <th>Buyer</th>
                    <th>Payment</th>
                    <th>Status</th>
                    <th style={{ textAlign: 'right' }}>Your payout</th>
                  </tr>
                </thead>
                <tbody>
                  {myOrders.map((o) => (
                    <tr key={o.id}>
                      <td style={{ fontWeight: 600 }}>{o.id}</td>
                      <td>
                        <div className="row">
                          <span style={{ width: 24, height: 24, borderRadius: 6, background: o.swatch, flexShrink: 0 }} />
                          <span>{o.listingTitle}</span>
                        </div>
                      </td>
                      <td className="text-muted">{o.buyer.name}</td>
                      <td><Badge tone={PAYMENT_LABELS[o.payment].tone} dot>{PAYMENT_LABELS[o.payment].text}</Badge></td>
                      <td><Badge tone={STATUS_LABELS[o.status].tone}>{STATUS_LABELS[o.status].text}</Badge></td>
                      <td style={{ textAlign: 'right', fontWeight: 700 }}>
                        ₹{o.payout.toLocaleString('en-IN')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* ---------- RIGHT COLUMN ---------- */}
        <div className="col" style={{ gap: 'var(--s5)' }}>

          {/* money */}
          <div className="card">
            <h4 className="card-title mb-4">Money</h4>

            <div className="row-between">
              <span className="text-sm text-muted">Pending payout</span>
              <span style={{ fontWeight: 700 }}>₹{s.pendingPayout.toLocaleString('en-IN')}</span>
            </div>
            <div className="row-between mt-3">
              <span className="text-sm text-muted">Average price</span>
              <span style={{ fontWeight: 700 }}>₹{s.avgPricePerKg}/kg</span>
            </div>
            <div className="row-between mt-3">
              <span className="text-sm text-muted">Settled via Razorpay</span>
              <Badge tone="ok" dot>Auto</Badge>
            </div>

            <div className="divider" />
            <GlassButton variant="dark" block>Withdraw to bank</GlassButton>
          </div>

          {/* profile completeness */}
          <div className="card">
            <div className="row-between mb-3">
              <h4 className="card-title">Profile strength</h4>
              <span style={{ fontWeight: 700 }}>{s.profileScore}%</span>
            </div>
            <div className="progress">
              <div className="progress-fill" style={{ width: `${s.profileScore}%` }} />
            </div>
            <p className="text-xs text-muted mt-3">
              Add your GST certificate and pickup address to reach 100% and rank
              higher in buyer search.
            </p>
            <div className="mt-4">
              <GlassButton variant="light" size="sm" block>Complete profile</GlassButton>
            </div>
          </div>

          {/* activity feed */}
          <div className="card card--flush">
            <div className="card-head">
              <h4 className="card-title">Recent activity</h4>
            </div>
            <div className="card-body col" style={{ gap: 'var(--s4)' }}>
              {SELLER_ACTIVITY.map((a, i) => (
                <div className="row-top" key={i}>
                  <span style={{ fontSize: 16 }}>{a.icon}</span>
                  <div className="grow">
                    <div className="text-sm" style={{ fontWeight: 500 }}>{a.text}</div>
                    <div className="text-xs text-muted">{a.meta} · {a.time}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
