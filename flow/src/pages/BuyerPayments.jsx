import { Link } from 'react-router-dom'

import useApi from '../hooks/useApi.js'
import StatCard from '../components/StatCard.jsx'
import StateView from '../components/StateView.jsx'
import Badge from '../components/Badge.jsx'
import { DASH, date, rupees } from '../lib/format.js'
import { PAYMENT_STATUS, label } from '../lib/labels.js'

/* PAYMENTS (/buyer/payments): every order's payment, as recorded by the
   server after the gateway confirmed it. The payment id is Razorpay's
   ("pay_…"), or "sim_pay_…" in simulated mode. Totals from /buyer/summary. */
export default function BuyerPayments() {
  const summary = useApi('/buyer/summary')
  const orders = useApi('/orders', { pageSize: 50 })

  const items = orders.data?.items ?? []
  const refunded = items.filter((o) => o.payment === 'refunded').reduce((sum, o) => sum + o.amount, 0)

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Payments</span>
          <h2>What you've paid</h2>
          <p className="text-sm text-muted">Payments are confirmed by the server with Razorpay before an order counts as paid.</p>
        </div>
      </div>

      <div className="grid-3">
        <StatCard icon="₹" value={summary.data ? rupees(summary.data.spentRupees, { decimals: true }) : '…'} label="Total paid (not refunded)" />
        <StatCard icon="↺" value={orders.data ? rupees(refunded, { decimals: true }) : '…'} label="Refunded to you" />
        <StatCard icon="📦" value={summary.data ? summary.data.activeOrders : '…'} label="Orders still on the way" />
      </div>

      <div className="card card--flush mt-5">
        <div className="card-head"><h4 className="card-title">Payment history</h4></div>
        {orders.loading && !orders.data ? (
          <StateView status="loading" rows={4} />
        ) : orders.error ? (
          <StateView status="error" message={orders.error} onAction={orders.reload} />
        ) : items.length === 0 ? (
          <StateView status="empty" icon="₹" title="No payments yet" message="Your payments show up here after your first order." />
        ) : (
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr><th>Order</th><th>Lot</th><th>Method</th><th>Payment id</th><th>Status</th><th style={{ textAlign: 'right' }}>Amount</th></tr>
              </thead>
              <tbody>
                {items.map((o) => (
                  <tr key={o.id}>
                    <td><Link to={`/buyer/orders/${o.id}`} style={{ fontWeight: 600 }}>{o.code}</Link><div className="text-xs text-muted">{date(o.placedOn)}</div></td>
                    <td>{o.listingTitle}<div className="text-xs text-muted">{o.factory.name}</div></td>
                    <td>{o.method ?? DASH}</td>
                    <td className="text-xs mono">{o.razorpayId ?? DASH}</td>
                    <td><Badge tone={label(PAYMENT_STATUS, o.payment).tone} dot>{label(PAYMENT_STATUS, o.payment).text}</Badge></td>
                    <td style={{ textAlign: 'right', fontWeight: 700 }}>{rupees(o.amount, { decimals: true })}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  )
}
