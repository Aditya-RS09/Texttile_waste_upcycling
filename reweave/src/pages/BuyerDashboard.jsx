/* ==========================================================================
   BuyerDashboard.jsx  —  THE BUYER'S DASHBOARD
   --------------------------------------------------------------------------
   This is the side that BUYS (bag makers, toy makers, artisans, students).

     1. HERO      dark glass strip -> "Browse fabric" call to action
     2. STATS     4 KPI tiles: bought, spent, active orders, saved lots
     3. LEFT      matched-for-you lots + my orders table
     4. RIGHT     what I buy chart, my impact, activity feed

   Notice this page reuses the SAME components as the seller dashboard
   (StatCard, ListingCard, BarChart, Badge, GlassButton) — only the data and
   the wording change. That is the point of splitting components out.
   ========================================================================== */

import { useAuth } from '../context/AuthContext.jsx'
import { BUYER_SUMMARY, BUYER_CHART, BUYER_ACTIVITY } from '../data/dashboard.js'
import { LISTINGS } from '../data/listings.js'
import { ORDERS, STATUS_LABELS, PAYMENT_LABELS } from '../data/orders.js'

import GlassButton from '../components/GlassButton.jsx'
import StatCard from '../components/StatCard.jsx'
import ListingCard from '../components/ListingCard.jsx'
import BarChart from '../components/BarChart.jsx'
import Badge from '../components/Badge.jsx'

export default function BuyerDashboard() {
  const { user } = useAuth()
  const b = BUYER_SUMMARY

  // "matched for you" = live lots whose tags overlap what this buyer likes
  const interests = user.interests ?? ['cotton']
  const matched = LISTINGS
    .filter((l) => l.status === 'live')
    .filter((l) => l.tags.some((t) => interests.includes(t)))
    .slice(0, 3)

  // fall back to any live lots if the demo buyer has no interests set
  const shown = matched.length ? matched : LISTINGS.filter((l) => l.status === 'live').slice(0, 3)

  const myOrders = ORDERS.filter((o) => o.buyer.name === user.name)

  return (
    <>
      {/* ================= 1. HERO ================= */}
      <section className="mesh hero-card">
        <div className="mesh-blob" />
        <div className="row-between wrap" style={{ gap: 'var(--s5)' }}>
          <div>
            <span className="eyebrow eyebrow--light">
              {b.matchAccuracy}% of matches rated useful
            </span>
            <h3 className="mt-3">Fabric that was going to be thrown away.</h3>
            <p className="text-sm mt-3" style={{ color: 'rgba(255,255,255,.7)', maxWidth: '46ch' }}>
              Real off-cuts from working garment units, graded and priced.
              Pay online, we arrange the pickup and delivery.
            </p>
          </div>

          <div className="row wrap">
            <GlassButton variant="primary" size="lg">⌕ Browse fabric</GlassButton>
            <GlassButton variant="clear" size="lg">My saved lots</GlassButton>
          </div>
        </div>
      </section>

      {/* ================= page title ================= */}
      <div className="page-head">
        <div>
          <span className="eyebrow">Buyer dashboard</span>
          <h2>Welcome back, {user.name}</h2>
          <p className="text-sm text-muted">
            {user.businessType} · {user.city}
            {user.verified && <> · <Badge tone="ok" dot>Verified buyer</Badge></>}
          </p>
        </div>
        <GlassButton variant="light">⚙ Match preferences</GlassButton>
      </div>

      {/* ================= 2. THE FOUR KPI TILES ================= */}
      <div className="grid-4">
        <StatCard icon="🧵" value={`${b.fabricBoughtKg} kg`} label="Fabric bought" delta="+48 kg this month" />
        <StatCard icon="₹" value={`₹${b.spentRupees.toLocaleString('en-IN')}`} label="Total spent" delta={`${b.avgSavingPercent}% below new fabric`} />
        <StatCard icon="📦" value={b.activeOrders} label="Active orders" delta={`${b.deliveredThisMonth} delivered`} />
        <StatCard icon="♡" value={b.savedLots} label="Saved lots" delta="4 dropped in price" />
      </div>

      {/* ================= 3 + 4. TWO COLUMNS ================= */}
      <div className="dash-split mt-5">

        {/* ---------- LEFT COLUMN ---------- */}
        <div className="col" style={{ gap: 'var(--s5)' }}>

          {/* matched for you */}
          <div className="card card--flush">
            <div className="card-head">
              <div>
                <h4 className="card-title">Matched for you</h4>
                <p className="text-xs text-muted">
                  Based on {interests.join(' · ')}
                </p>
              </div>
              <button className="btn btn--link">See all →</button>
            </div>
            <div className="card-body">
              <div className="grid-3">
                {shown.map((l) => (
                  <ListingCard
                    key={l.id}
                    listing={l}
                    action={<GlassButton variant="primary" size="sm">Buy</GlassButton>}
                  />
                ))}
              </div>
            </div>
          </div>

          {/* my orders */}
          <div className="card card--flush">
            <div className="card-head">
              <h4 className="card-title">My orders</h4>
              <Badge>{myOrders.length} total</Badge>
            </div>
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>Order</th>
                    <th>Fabric</th>
                    <th>From</th>
                    <th>Payment</th>
                    <th>Status</th>
                    <th style={{ textAlign: 'right' }}>Amount</th>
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
                      <td className="text-muted">{o.factory.name}</td>
                      <td><Badge tone={PAYMENT_LABELS[o.payment].tone} dot>{PAYMENT_LABELS[o.payment].text}</Badge></td>
                      <td><Badge tone={STATUS_LABELS[o.status].tone}>{STATUS_LABELS[o.status].text}</Badge></td>
                      <td style={{ textAlign: 'right', fontWeight: 700 }}>
                        ₹{o.amount.toLocaleString('en-IN')}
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

          {/* what I buy */}
          <div className="card">
            <div className="row-between mb-5">
              <div>
                <h4 className="card-title">What you buy</h4>
                <p className="text-xs text-muted">Kilograms per month</p>
              </div>
            </div>
            <BarChart data={BUYER_CHART} suffix=" kg" />
          </div>

          {/* my impact */}
          <div className="card">
            <h4 className="card-title mb-4">Your impact</h4>

            <div className="row-between">
              <span className="text-sm text-muted">Waste diverted</span>
              <span style={{ fontWeight: 700 }}>{b.fabricBoughtKg} kg</span>
            </div>
            <div className="row-between mt-3">
              <span className="text-sm text-muted">CO₂ avoided (est.)</span>
              <span style={{ fontWeight: 700 }}>{b.co2SavedKg.toLocaleString('en-IN')} kg</span>
            </div>
            <div className="row-between mt-3">
              <span className="text-sm text-muted">Saved vs new fabric</span>
              <span style={{ fontWeight: 700, color: 'var(--ok)' }}>{b.avgSavingPercent}%</span>
            </div>

            <div className="divider" />
            <p className="text-xs text-muted">
              Counted from delivered orders only. Supports UN SDG 12 —
              Responsible Consumption and Production.
            </p>
          </div>

          {/* activity feed */}
          <div className="card card--flush">
            <div className="card-head">
              <h4 className="card-title">Recent activity</h4>
            </div>
            <div className="card-body col" style={{ gap: 'var(--s4)' }}>
              {BUYER_ACTIVITY.map((a, i) => (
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
