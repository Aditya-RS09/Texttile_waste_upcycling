import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import api, { apiError, mediaUrl } from '../api/client.js'
import PhotoImage from '../components/PhotoImage.jsx'
import useApi from '../hooks/useApi.js'
import useCheckout, { isConfirmingPayment } from '../components/Checkout.jsx'
import { useToast } from '../components/Toast.jsx'
import GlassButton from '../components/GlassButton.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import StateView from '../components/StateView.jsx'
import Badge from '../components/Badge.jsx'
import { DASH, countdown, date, dateTime, kg, rupees } from '../lib/format.js'
import { ORDER_ACTION, ORDER_STATUS, PAYMENT_STATUS, PAYOUT_STATUS, label } from '../lib/labels.js'

/* ==========================================================================
   OrderDetail.jsx  —  ONE ORDER  (/seller|buyer|admin/orders/:id)
   --------------------------------------------------------------------------
   GET /orders/{id} returns the order *as this viewer may see it*:
     - contacts (phone, e-mail, pickup address) only once it's paid
     - `allowedActions`: the moves this viewer can make right now
       (services/order_rules.py). Buttons are drawn only from that list,
       so the page can never offer a move the server would refuse.
   A move -> confirm -> PATCH /orders/{id}/status -> the fresh order + timeline.
   An unpaid order of the buyer's own gets "Pay now" (the same checkout).
   ========================================================================== */

export default function OrderDetail({ role }) {
  const { id } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const { data: order, error, loading, reload, setData } = useApi(`/orders/${id}`)
  const checkout = useCheckout({ onPaid: reload, onCancelled: reload })
  const [move, setMove] = useState(null) // the status the user clicked, waiting for confirmation
  const [busy, setBusy] = useState(false)

  // re-render every second while the order waits for payment, so "Pay now · 14:32 left" counts down
  const [, setTick] = useState(0)
  const waiting = order?.status === 'placed'
  useEffect(() => {
    if (!waiting) return
    const timer = setInterval(() => setTick((n) => n + 1), 1000)
    return () => clearInterval(timer)
  }, [waiting])

  if (loading && !order) return <StateView status="loading" rows={6} label="Loading the order…" />
  if (error) return <StateView status="error" message={error} onAction={() => navigate(`/${role}/orders`)} actionLabel="All orders" />

  const status = label(ORDER_STATUS, order.status)
  const payment = label(PAYMENT_STATUS, order.payment)
  const hold = order.status === 'placed' && order.reservedUntil ? countdown(order.reservedUntil) : null
  const confirming = role === 'buyer' && isConfirmingPayment(order)
  const canPay = role === 'buyer' && order.status === 'placed' && !confirming && hold?.seconds > 0
  const lotLink = role === 'buyer' ? `/buyer/listings/${order.listingId}` : role === 'seller' ? `/seller/listings/${order.listingId}/edit` : null

  async function doMove() {
    setBusy(true)
    try {
      const { data } = await api.patch(`/orders/${order.id}/status`, { status: move })
      setData(data)
      toast.success(`${data.code}: ${label(ORDER_STATUS, data.status).text.toLowerCase()}.`)
      setMove(null)
    } catch (err) {
      toast.error(apiError(err))
      setMove(null)
      reload() // someone else may have moved it meanwhile
    } finally {
      setBusy(false)
    }
  }

  // the other side's details; hidden by the API until payment
  function Party({ title, party, isFactory }) {
    return (
      <div className="card card--pad-sm">
        <span className="label">{title}</span>
        <div className="mt-2"><strong>{party.name}</strong></div>
        <div className="text-sm text-muted">{party.city}</div>
        {party.phone ? (
          <dl className="contact mt-3">
            <div><dt>Phone</dt><dd><a href={`tel:${party.phone.replace(/\s/g, '')}`}>{party.phone}</a></dd></div>
            <div><dt>E-mail</dt><dd><a href={`mailto:${party.email}`}>{party.email}</a></dd></div>
            {isFactory && <div><dt>Pickup address</dt><dd>{party.pickupAddress ?? 'Not added yet'}</dd></div>}
          </dl>
        ) : (
          <p className="text-xs text-muted mt-3">Contact details are shared once the order is paid.</p>
        )}
      </div>
    )
  }

  return (
    <>
      <Link to={`/${role}/orders`} className="btn btn--link mb-4">← All orders</Link>

      <div className="page-head">
        <div>
          <span className="eyebrow">Order</span>
          <h2>{order.code}</h2>
          <p className="text-sm text-muted row wrap">
            <Badge tone={status.tone}>{status.text}</Badge>
            <Badge tone={payment.tone} dot>Payment: {payment.text}</Badge>
            <span>placed {date(order.placedOn)}</span>
          </p>
        </div>
        {(order.allowedActions.length > 0 || canPay) && (
          <div className="row wrap">
            {canPay && (
              <GlassButton variant="primary" onClick={() => checkout.buy(order.listingId)}>
                Pay now · {hold.text} left
              </GlassButton>
            )}
            {order.allowedActions.map((to) => {
              const a = ORDER_ACTION[to] ?? { label: to, variant: 'light' }
              return (
                <GlassButton key={to} variant={a.variant} onClick={() => setMove(to)}>{a.label}</GlassButton>
              )
            })}
          </div>
        )}
      </div>

      {order.needsRefund && (
        <div className="notice notice--bad mb-5" role="alert">
          This order was cancelled after money was taken. {role === 'admin' ? 'Refund the buyer below.' : 'Reweave will refund the buyer in full.'}
        </div>
      )}
      {confirming && (
        <div className="notice notice--warn mb-5" role="status">
          Confirming payment. <button type="button" className="btn btn--link" onClick={reload}>Refresh status</button>
        </div>
      )}
      {order.status === 'placed' && !canPay && !confirming && role === 'buyer' && (
        <div className="notice notice--warn mb-5">The payment hold has ended. Open the lot again to buy it.</div>
      )}

      <div className="dash-split">
        <div className="col" style={{ gap: 'var(--s5)' }}>
          {/* ---- the lot ---- */}
          <div className="card row-top">
            <div className="order-thumb" style={{ background: order.swatch ?? 'var(--line)' }}>
              <PhotoImage src={mediaUrl(order.thumbUrl)} alt="" />
            </div>
            <div className="grow">
              <h4>{lotLink ? <Link to={lotLink}>{order.listingTitle}</Link> : order.listingTitle}</h4>
              <div className="text-sm text-muted">{order.listingCode} · {kg(order.weightKg)} at {rupees(order.pricePerKg, { decimals: true })}/kg</div>
            </div>
          </div>

          {/* ---- timeline ---- */}
          <div className="card">
            <h4 className="card-title mb-4">Timeline</h4>
            <ol className="timeline">
              {order.events.map((e, i) => (
                <li key={i} className={'timeline-item timeline-item--' + label(ORDER_STATUS, e.status).tone}>
                  <div className="timeline-dot" aria-hidden="true" />
                  <div>
                    <strong>{label(ORDER_STATUS, e.status).text}</strong>
                    {e.note && <div className="text-sm text-muted">{e.note}</div>}
                    <time className="text-xs text-muted" dateTime={e.at}>{dateTime(e.at)}</time>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </div>

        <div className="col" style={{ gap: 'var(--s5)' }}>
          {/* ---- money ---- */}
          <div className="card">
            <h4 className="card-title mb-4">Money</h4>
            <div className="row-between"><span className="text-sm text-muted">Buyer pays</span><strong>{rupees(order.amount, { decimals: true })}</strong></div>
            <div className="row-between mt-3"><span className="text-sm text-muted">Reweave fee (5%)</span><span>{rupees(order.platformFee, { decimals: true })}</span></div>
            <div className="row-between mt-3"><span className="text-sm text-muted">Payout to the unit</span><strong>{rupees(order.payout, { decimals: true })}</strong></div>
            <div className="divider" />
            <div className="row-between"><span className="text-sm text-muted">Paid with</span><span>{order.method ?? DASH}</span></div>
            <div className="row-between mt-3"><span className="text-sm text-muted">Payment id</span><span className="text-xs mono">{order.razorpayId ?? DASH}</span></div>
            {role !== 'buyer' && (
              <div className="row-between mt-3">
                <span className="text-sm text-muted">Payout</span>
                <Badge tone={label(PAYOUT_STATUS, order.payoutStatus).tone}>{label(PAYOUT_STATUS, order.payoutStatus).text}</Badge>
              </div>
            )}
            {order.deliveredOn && <p className="text-xs text-muted mt-4">Delivered {date(order.deliveredOn)}.</p>}
          </div>

          {role !== 'buyer' && <Party title="Buyer" party={order.buyer} />}
          {role !== 'seller' && <Party title="Garment unit" party={order.factory} isFactory />}
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(move)}
        title={move ? ORDER_ACTION[move]?.label ?? move : ''}
        message={move ? ORDER_ACTION[move]?.confirm : ''}
        confirmLabel={move ? ORDER_ACTION[move]?.label ?? 'Confirm' : 'Confirm'}
        danger={move === 'refunded' || move === 'cancelled'}
        busy={busy}
        onConfirm={doMove}
        onCancel={() => setMove(null)}
      />
      {checkout.dialog}
    </>
  )
}
