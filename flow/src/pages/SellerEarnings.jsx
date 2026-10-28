import { useState } from 'react'
import { Link } from 'react-router-dom'

import api, { apiError } from '../api/client.js'
import useApi from '../hooks/useApi.js'
import downloadFile from '../lib/download.js'
import { useToast } from '../components/Toast.jsx'
import GlassButton from '../components/GlassButton.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import StatCard from '../components/StatCard.jsx'
import StateView from '../components/StateView.jsx'
import Badge from '../components/Badge.jsx'
import { date, rupees } from '../lib/format.js'
import { ORDER_STATUS, PAYOUT_STATUS, label } from '../lib/labels.js'

/* ==========================================================================
   SellerEarnings.jsx  —  EARNINGS  (/seller/earnings)
   --------------------------------------------------------------------------
   /seller/summary  -> withdrawable (delivered, not withdrawn), upcoming (paid,
                       not delivered yet), total earned
   /orders          -> one row per sale with its payout and payout status
   "Withdraw to bank" -> POST /seller/withdraw. This is a SIMULATED settlement
     (real payouts need RazorpayX + KYC, out of scope; docs/decisions.md):
     it marks every delivered, unsettled payout as withdrawn.
   "Download report" -> GET /seller/report.csv (opens in Excel)
   ========================================================================== */

const MONEY_STATUSES = ['paid', 'picked_up', 'in_transit', 'delivered']

export default function SellerEarnings() {
  const toast = useToast()
  const summary = useApi('/seller/summary')
  const orders = useApi('/orders', { pageSize: 50 })
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)

  async function withdraw() {
    setBusy(true)
    try {
      const { data } = await api.post('/seller/withdraw')
      toast.success(`${rupees(data.settledRupees, { decimals: true })} withdrawn for ${data.orders.join(', ')} (simulated).`)
      setConfirming(false)
      summary.reload()
      orders.reload()
    } catch (err) {
      toast.error(apiError(err))
      setConfirming(false)
    } finally {
      setBusy(false)
    }
  }

  async function report() {
    try {
      const name = await downloadFile('/seller/report.csv', 'reweave-report.csv')
      toast.success(`Saved ${name}`)
    } catch (err) {
      toast.error(apiError(err))
    }
  }

  if (summary.loading && !summary.data) return <StateView status="loading" rows={6} />
  if (summary.error) return <StateView status="error" message={summary.error} onAction={summary.reload} />
  const s = summary.data
  const sales = (orders.data?.items ?? []).filter((o) => MONEY_STATUSES.includes(o.status))

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Earnings</span>
          <h2>Your money</h2>
          <p className="text-sm text-muted">Payouts unlock when an order is delivered. Reweave keeps a 5% fee.</p>
        </div>
        <GlassButton variant="light" onClick={report}>⤓ Download report</GlassButton>
      </div>

      <div className="grid-4">
        <StatCard icon="₹" value={rupees(s.withdrawablePayout, { decimals: true })} label="Ready to withdraw" />
        <StatCard icon="⏳" value={rupees(s.upcomingPayout, { decimals: true })} label="On the way (paid, not delivered yet)" />
        <StatCard icon="∑" value={rupees(s.earnedRupees, { decimals: true })} label="Earned from delivered orders"
          delta={s.earnedThisMonthRupees ? `+${rupees(s.earnedThisMonthRupees)} this month` : undefined} />
        <StatCard icon="⚖" value={s.avgPricePerKg == null ? '—' : `${rupees(s.avgPricePerKg, { decimals: true })}/kg`} label="Average price you got" />
      </div>

      <div className="card mt-5 row-between wrap">
        <div>
          <h4 className="card-title">Withdraw to bank</h4>
          <p className="text-sm text-muted">
            {s.withdrawablePayout > 0
              ? `${rupees(s.withdrawablePayout, { decimals: true })} from delivered orders is ready.`
              : 'Nothing to withdraw yet. Delivered orders unlock their payout here.'}
          </p>
          <p className="text-xs text-muted mt-2">Simulated for this project: no real bank transfer happens (that needs RazorpayX and KYC).</p>
        </div>
        <GlassButton variant="dark" onClick={() => setConfirming(true)} disabled={!(s.withdrawablePayout > 0)}>
          Withdraw {s.withdrawablePayout > 0 ? rupees(s.withdrawablePayout, { decimals: true }) : ''}
        </GlassButton>
      </div>

      <div className="card card--flush mt-5">
        <div className="card-head">
          <h4 className="card-title">Payouts by order</h4>
          <Link to="/seller/orders" className="btn btn--link">All orders →</Link>
        </div>
        {orders.loading && !orders.data ? (
          <StateView status="loading" rows={3} />
        ) : orders.error ? (
          <StateView status="error" message={orders.error} onAction={orders.reload} />
        ) : sales.length === 0 ? (
          <StateView status="empty" icon="₹" title="No sales yet" message="Paid orders and their payouts show up here." />
        ) : (
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr><th>Order</th><th>Lot</th><th>Order status</th><th>Payout</th><th style={{ textAlign: 'right' }}>Amount</th></tr>
              </thead>
              <tbody>
                {sales.map((o) => (
                  <tr key={o.id}>
                    <td><Link to={`/seller/orders/${o.id}`} style={{ fontWeight: 600 }}>{o.code}</Link><div className="text-xs text-muted">{date(o.placedOn)}</div></td>
                    <td>{o.listingTitle}</td>
                    <td><Badge tone={label(ORDER_STATUS, o.status).tone}>{label(ORDER_STATUS, o.status).text}</Badge></td>
                    <td>
                      {o.status === 'delivered'
                        ? <Badge tone={label(PAYOUT_STATUS, o.payoutStatus).tone} dot>{label(PAYOUT_STATUS, o.payoutStatus).text}</Badge>
                        : <span className="text-xs text-muted">after delivery</span>}
                    </td>
                    <td style={{ textAlign: 'right', fontWeight: 700 }}>{rupees(o.payout, { decimals: true })}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={confirming}
        title={`Withdraw ${rupees(s.withdrawablePayout, { decimals: true })}?`}
        message="Every delivered order's payout will be marked as withdrawn. This is a simulated bank transfer for the project demo."
        confirmLabel="Withdraw"
        busy={busy}
        onConfirm={withdraw}
        onCancel={() => setConfirming(false)}
      />
    </>
  )
}
