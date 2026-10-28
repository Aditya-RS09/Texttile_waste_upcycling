import { Link } from 'react-router-dom'

import { apiError } from '../api/client.js'
import { useAuth } from '../context/AuthContext.jsx'
import useApi from '../hooks/useApi.js'
import downloadFile from '../lib/download.js'
import greeting, { change } from '../lib/greeting.js'
import { kg, percent, rupees } from '../lib/format.js'
import { useToast } from '../components/Toast.jsx'

import GlassButton from '../components/GlassButton.jsx'
import StatCard from '../components/StatCard.jsx'
import ListingCard from '../components/ListingCard.jsx'
import BarChart from '../components/BarChart.jsx'
import Badge from '../components/Badge.jsx'
import StateView from '../components/StateView.jsx'
import OrderList from '../components/OrderList.jsx'
import ActivityFeed from '../components/ActivityFeed.jsx'

/* ==========================================================================
   SellerDashboard.jsx  —  THE GARMENT UNIT'S HOME  (/seller)
   --------------------------------------------------------------------------
   Every number comes from the API (backend/app/services/dashboard.py):
     /seller/summary   KPI tiles, money, profile score, and the deltas
     /seller/chart     kg listed per month (last 6)
     /seller/activity  the newest notifications
     /listings/mine    3 newest lots          /orders   5 newest orders
   A number the server doesn't have yet (null) shows as "—", never a guess.
   ========================================================================== */

export default function SellerDashboard() {
  const { user } = useAuth()
  const toast = useToast()
  const summary = useApi('/seller/summary')
  const chart = useApi('/seller/chart')
  const activity = useApi('/seller/activity')
  const recent = useApi('/listings/mine', { pageSize: 3 })
  const orders = useApi('/orders', { pageSize: 5 })
  const s = summary.data

  async function report() {
    try {
      toast.success(`Saved ${await downloadFile('/seller/report.csv', 'reweave-report.csv')}`)
    } catch (err) {
      toast.error(apiError(err))
    }
  }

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
          <h2>{greeting()}, {user.name}</h2>
          <p className="text-sm text-muted">
            {user.businessType} · {user.city}
            {user.verified && <> · <Badge tone="ok" dot>Verified unit</Badge></>}
          </p>
        </div>
        <GlassButton variant="light" onClick={report}>⤓ Download report</GlassButton>
      </div>

      {/* ================= 2. THE FOUR KPI TILES ================= */}
      {summary.error ? (
        <StateView status="error" message={summary.error} onAction={summary.reload} />
      ) : !s ? (
        <StateView status="loading" rows={2} label="Loading your numbers…" />
      ) : (
        <div className="grid-4">
          <StatCard icon="⚖" value={kg(s.wasteSavedKg)} label="Waste saved from landfill"
            delta={change(s.wasteSavedChangePercent) ?? (s.wasteSavedThisMonthKg ? `+${kg(s.wasteSavedThisMonthKg)} this month` : undefined)}
            down={s.wasteSavedChangePercent < 0} />
          <StatCard icon="₹" value={rupees(s.earnedRupees)} label="Total earned"
            delta={s.earnedThisMonthRupees ? `+${rupees(s.earnedThisMonthRupees)} this month` : undefined} />
          <StatCard icon="▤" value={s.liveListings} label="Live listings"
            delta={s.listingsAddedThisWeek ? `${s.listingsAddedThisWeek} added this week` : undefined} />
          <StatCard icon="🤖" value={percent(s.aiKeptPercent)} label="AI descriptions kept as-is"
            delta={s.aiDrafts ? `of ${s.aiDrafts} AI drafts · target 85%` : 'no AI drafts yet · target 85%'} muted />
        </div>
      )}

      {/* ================= 3 + 4. TWO COLUMNS ================= */}
      <div className="dash-split mt-5">
        {/* ---------- LEFT COLUMN ---------- */}
        <div className="col" style={{ gap: 'var(--s5)' }}>
          <div className="card">
            <div className="row-between mb-5">
              <div>
                <h4 className="card-title">Fabric posted</h4>
                <p className="text-xs text-muted">Kilograms listed each month</p>
              </div>
              {s && (s.postedChangePercent != null
                ? <Badge tone={s.postedChangePercent >= 0 ? 'ok' : 'bad'} dot>{change(s.postedChangePercent)}</Badge>
                : <Badge>{kg(s.postedThisMonthKg)} this month</Badge>)}
            </div>
            {chart.data ? <BarChart data={chart.data} suffix=" kg" /> : <StateView status={chart.error ? 'error' : 'loading'} message={chart.error} onAction={chart.reload} rows={2} />}
          </div>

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
                      <ListingCard key={l.id} listing={l} to={editable ? `/seller/listings/${l.id}/edit` : undefined}
                        action={editable && <GlassButton as="link" to={`/seller/listings/${l.id}/edit`} variant="light" size="sm">Edit</GlassButton>} />
                    )
                  })}
                </div>
              )}
            </div>
          </div>

          <div className="card card--flush">
            <div className="card-head">
              <h4 className="card-title">Orders received</h4>
              <div className="row">
                {s?.ordersToPack > 0 && <Badge tone="warn">{s.ordersToPack} to pack</Badge>}
                <Link to="/seller/orders" className="btn btn--link">All orders →</Link>
              </div>
            </div>
            {orders.loading && !orders.data ? (
              <StateView status="loading" rows={3} />
            ) : orders.error ? (
              <StateView status="error" message={orders.error} onAction={orders.reload} />
            ) : orders.data.items.length === 0 ? (
              <StateView status="empty" icon="↻" title="No orders yet" message="When a buyer pays for a lot, it shows up here." />
            ) : (
              <OrderList orders={orders.data.items} role="seller" />
            )}
          </div>
        </div>

        {/* ---------- RIGHT COLUMN ---------- */}
        <div className="col" style={{ gap: 'var(--s5)' }}>
          <div className="card">
            <h4 className="card-title mb-4">Money</h4>
            <div className="row-between">
              <span className="text-sm text-muted">Pending payout</span>
              <span style={{ fontWeight: 700 }}>{s ? rupees(s.pendingPayout, { decimals: true }) : '…'}</span>
            </div>
            <div className="row-between mt-3">
              <span className="text-sm text-muted">Ready to withdraw</span>
              <span style={{ fontWeight: 700 }}>{s ? rupees(s.withdrawablePayout, { decimals: true }) : '…'}</span>
            </div>
            <div className="row-between mt-3">
              <span className="text-sm text-muted">Average price</span>
              <span style={{ fontWeight: 700 }}>{s ? (s.avgPricePerKg == null ? '—' : `${rupees(s.avgPricePerKg, { decimals: true })}/kg`) : '…'}</span>
            </div>
            <div className="row-between mt-3">
              <span className="text-sm text-muted">Settlement</span>
              <Badge tone="warn" dot>Simulated</Badge>
            </div>
            <div className="divider" />
            <GlassButton as="link" to="/seller/earnings" variant="dark" block>Withdraw to bank</GlassButton>
          </div>

          <div className="card">
            <div className="row-between mb-3">
              <h4 className="card-title">Profile strength</h4>
              <span style={{ fontWeight: 700 }}>{user.profileScore ?? s?.profileScore ?? 0}%</span>
            </div>
            <div className="progress">
              <div className="progress-fill" style={{ width: `${user.profileScore ?? s?.profileScore ?? 0}%` }} />
            </div>
            <p className="text-xs text-muted mt-3">
              {user.profileMissing?.length
                ? `Add ${user.profileMissing.join(', ').toLowerCase()} to reach 100% and rank higher in buyer search.`
                : 'Your profile is complete.'}
            </p>
            {user.profileMissing?.length > 0 && (
              <div className="mt-4">
                <GlassButton as="link" to="/seller/settings" variant="light" size="sm" block>Complete profile</GlassButton>
              </div>
            )}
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
