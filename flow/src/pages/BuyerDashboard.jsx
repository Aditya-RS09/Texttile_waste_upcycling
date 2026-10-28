import { Link } from 'react-router-dom'

import { useAuth } from '../context/AuthContext.jsx'
import useApi from '../hooks/useApi.js'
import greeting from '../lib/greeting.js'
import { DASH, kg, rupees } from '../lib/format.js'

import GlassButton from '../components/GlassButton.jsx'
import StatCard from '../components/StatCard.jsx'
import BarChart from '../components/BarChart.jsx'
import Badge from '../components/Badge.jsx'
import StateView from '../components/StateView.jsx'
import OrderList from '../components/OrderList.jsx'
import ActivityFeed from '../components/ActivityFeed.jsx'
import MatchedLots from '../components/MatchedLots.jsx'

/* ==========================================================================
   BuyerDashboard.jsx  —  THE BUYER'S HOME  (/buyer)
   --------------------------------------------------------------------------
     /buyer/summary    KPI tiles, impact, match accuracy
     /buyer/chart      kg bought per month (last 6)
     /buyer/activity   newest notifications
     /listings/matched "Matched for you" (components/MatchedLots.jsx)
     /orders           5 newest orders
   null from the API (no data yet) shows as "—", never a guess.
   ========================================================================== */

export default function BuyerDashboard() {
  const { user } = useAuth()
  const summary = useApi('/buyer/summary')
  const chart = useApi('/buyer/chart')
  const activity = useApi('/buyer/activity')
  const orders = useApi('/orders', { pageSize: 5 })
  const b = summary.data

  return (
    <>
      {/* ================= 1. HERO ================= */}
      <section className="mesh hero-card">
        <div className="mesh-blob" />
        <div className="row-between wrap" style={{ gap: 'var(--s5)' }}>
          <div>
            <span className="eyebrow eyebrow--light">
              {b?.matchAccuracy != null
                ? `${b.matchAccuracy}% of your rated matches were useful`
                : 'Rate your matches with 👍 / 👎 to sharpen them'}
            </span>
            <h3 className="mt-3">Fabric that was going to be thrown away.</h3>
            <p className="text-sm mt-3" style={{ color: 'rgba(255,255,255,.7)', maxWidth: '46ch' }}>
              Real off-cuts from working garment units, graded and priced.
              Pay online, we arrange the pickup and delivery.
            </p>
          </div>
          <div className="row wrap">
            <GlassButton as="link" to="/buyer/browse" variant="primary" size="lg">⌕ Browse fabric</GlassButton>
            <GlassButton as="link" to="/buyer/saved" variant="clear" size="lg">My saved lots</GlassButton>
          </div>
        </div>
      </section>

      {/* ================= page title ================= */}
      <div className="page-head">
        <div>
          <span className="eyebrow">Buyer dashboard</span>
          <h2>{greeting()}, {user.name}</h2>
          <p className="text-sm text-muted">
            {user.businessType} · {user.city}
            {user.verified && <> · <Badge tone="ok" dot>Verified buyer</Badge></>}
          </p>
        </div>
        <GlassButton as="link" to="/buyer/settings#interests" variant="light">⚙ Match preferences</GlassButton>
      </div>

      {/* ================= 2. THE FOUR KPI TILES ================= */}
      {summary.error ? (
        <StateView status="error" message={summary.error} onAction={summary.reload} />
      ) : !b ? (
        <StateView status="loading" rows={2} label="Loading your numbers…" />
      ) : (
        <div className="grid-4">
          <StatCard icon="🧵" value={kg(b.fabricBoughtKg)} label="Fabric bought (delivered)"
            delta={b.boughtThisMonthKg ? `+${kg(b.boughtThisMonthKg)} this month` : undefined} />
          <StatCard icon="₹" value={rupees(b.spentRupees)} label="Total spent"
            delta={b.avgSavingPercent != null ? `${b.avgSavingPercent}% below new fabric` : undefined} />
          <StatCard icon="📦" value={b.activeOrders} label="Active orders"
            delta={`${b.deliveredThisMonth} delivered this month`} muted />
          <StatCard icon="♡" value={b.savedLots} label="Saved lots"
            delta={b.savedLots ? `${b.savedLotsAvailable} still for sale` : undefined} muted />
        </div>
      )}

      {/* ================= 3 + 4. TWO COLUMNS ================= */}
      <div className="dash-split mt-5">
        {/* ---------- LEFT COLUMN ---------- */}
        <div className="col" style={{ gap: 'var(--s5)' }}>
          <MatchedLots onRated={() => summary.reload()} />

          <div className="card card--flush">
            <div className="card-head">
              <h4 className="card-title">My orders</h4>
              <Link to="/buyer/orders" className="btn btn--link">All orders →</Link>
            </div>
            {orders.loading && !orders.data ? (
              <StateView status="loading" rows={3} />
            ) : orders.error ? (
              <StateView status="error" message={orders.error} onAction={orders.reload} />
            ) : orders.data.items.length === 0 ? (
              <StateView status="empty" icon="📦" title="No orders yet" message="Lots you buy show up here." />
            ) : (
              <OrderList orders={orders.data.items} role="buyer" />
            )}
          </div>
        </div>

        {/* ---------- RIGHT COLUMN ---------- */}
        <div className="col" style={{ gap: 'var(--s5)' }}>
          <div className="card">
            <div className="mb-5">
              <h4 className="card-title">What you buy</h4>
              <p className="text-xs text-muted">Kilograms paid for, per month</p>
            </div>
            {chart.data ? <BarChart data={chart.data} suffix=" kg" /> : <StateView status={chart.error ? 'error' : 'loading'} message={chart.error} onAction={chart.reload} rows={2} />}
          </div>

          <div className="card">
            <h4 className="card-title mb-4">Your impact</h4>
            <div className="row-between">
              <span className="text-sm text-muted">Waste diverted</span>
              <span style={{ fontWeight: 700 }}>{b ? kg(b.fabricBoughtKg) : '…'}</span>
            </div>
            <div className="row-between mt-3">
              <span className="text-sm text-muted">CO₂ avoided</span>
              <span style={{ fontWeight: 700 }}>{b ? (b.co2SavedKg == null ? DASH : kg(b.co2SavedKg)) : '…'}</span>
            </div>
            <div className="row-between mt-3">
              <span className="text-sm text-muted">Saved vs new fabric</span>
              <span style={{ fontWeight: 700, color: 'var(--ok)' }}>{b ? (b.avgSavingPercent == null ? DASH : `${b.avgSavingPercent}%`) : '…'}</span>
            </div>
            <div className="divider" />
            <p className="text-xs text-muted">
              Counted from delivered orders only. Supports UN SDG 12 — Responsible Consumption and Production.
            </p>
            <Link to="/buyer/impact" className="btn btn--link mt-3">See your impact →</Link>
          </div>

          <div className="card card--flush">
            <div className="card-head"><h4 className="card-title">Recent activity</h4></div>
            <div className="card-body">
              {activity.data ? <ActivityFeed items={activity.data} /> : <StateView status={activity.error ? 'error' : 'loading'} message={activity.error} onAction={activity.reload} rows={3} />}
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
