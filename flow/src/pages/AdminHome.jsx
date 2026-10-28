import { Link } from 'react-router-dom'

import { useAuth } from '../context/AuthContext.jsx'
import useApi from '../hooks/useApi.js'
import StatCard from '../components/StatCard.jsx'
import StateView from '../components/StateView.jsx'
import { kg, rupees } from '../lib/format.js'

/* ==========================================================================
   AdminHome.jsx  —  THE ADMIN'S TO-DO LIST  (/admin)
   --------------------------------------------------------------------------
   Admins verify garment units, act as the (simulated) delivery partner
   (picked up -> in transit -> delivered) and handle refunds. Each card here
   is a live count with a link straight to that work:
     /admin/units                          units, ready-to-verify flag
     /orders?status=picked_up|in_transit   deliveries to move
     /orders?status=cancelled              -> needsRefund
     /public/stats                         platform totals
   ========================================================================== */
export default function AdminHome() {
  const { user } = useAuth()
  const units = useApi('/admin/units')
  const pickedUp = useApi('/orders', { status: 'picked_up', pageSize: 1 })
  const inTransit = useApi('/orders', { status: 'in_transit', pageSize: 1 })
  const paid = useApi('/orders', { status: 'paid', pageSize: 1 })
  const cancelled = useApi('/orders', { status: 'cancelled', pageSize: 50 })
  const stats = useApi('/public/stats')

  const unverified = units.data?.filter((u) => !u.verified) ?? []
  const ready = unverified.filter((u) => u.readyToVerify)
  const refunds = cancelled.data?.items.filter((o) => o.needsRefund) ?? []
  const n = (q) => (q.data ? q.data.total : '…')

  const todo = [
    { icon: '✓', count: units.data ? ready.length : '…', title: 'Units ready to verify', text: `${unverified.length} unverified in total; ${ready.length} have GST and a pickup address.`, to: '/admin/units?verified=false' },
    { icon: '🚚', count: n(pickedUp), title: 'Picked up → mark in transit', text: 'The seller has handed these over to the delivery partner.', to: '/admin/orders?status=picked_up' },
    { icon: '📍', count: n(inTransit), title: 'In transit → mark delivered', text: 'Delivering records the impact and unlocks the seller’s payout.', to: '/admin/orders?status=in_transit' },
    { icon: '↺', count: cancelled.data ? refunds.length : '…', title: 'Refunds needed', text: 'Cancelled after the money was taken (e.g. a late payment).', to: '/admin/orders?status=cancelled' },
  ]

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Admin</span>
          <h2>Welcome, {user.name}</h2>
          <p className="text-sm text-muted">Verify units, move deliveries along, and refund when an order can't be completed.</p>
        </div>
      </div>

      {stats.error ? (
        <StateView status="error" message={stats.error} onAction={stats.reload} />
      ) : (
        <div className="grid-4">
          <StatCard icon="⚖" value={stats.data ? kg(stats.data.wasteSavedKg) : '…'} label="Waste saved (delivered)" />
          <StatCard icon="₹" value={stats.data ? rupees(stats.data.earnedByFactoriesRupees) : '…'} label="Paid out to units" />
          <StatCard icon="▤" value={stats.data?.liveListings ?? '…'} label="Live listings" />
          <StatCard icon="🏭" value={stats.data?.units ?? '…'} label="Garment units"
            delta={paid.data ? `${paid.data.total} paid ${paid.data.total === 1 ? 'order' : 'orders'} waiting for pickup` : undefined} muted />
        </div>
      )}

      <h4 className="card-title mt-6 mb-4">To do</h4>
      <div className="grid-2">
        {todo.map((t) => (
          <Link key={t.title} to={t.to} className="card todo">
            <span className="todo-icon" aria-hidden="true">{t.icon}</span>
            <span className="grow">
              <strong>{t.title}</strong>
              <span className="text-sm text-muted">{t.text}</span>
            </span>
            <span className="todo-count">{t.count}</span>
          </Link>
        ))}
      </div>
    </>
  )
}
