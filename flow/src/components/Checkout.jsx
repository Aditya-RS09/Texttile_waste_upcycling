import { useEffect, useState } from 'react'

import api, { apiError } from '../api/client.js'
import loadScript from '../lib/loadScript.js'
import { countdown, kg, rupees } from '../lib/format.js'
import { useToast } from './Toast.jsx'
import Modal from './Modal.jsx'
import GlassButton from './GlassButton.jsx'

/* ==========================================================================
   Checkout.jsx  —  BUYING ONE LOT  (used by Listing detail and, later, orders)
   --------------------------------------------------------------------------
     const checkout = useCheckout({ onPaid, onSold })
     <GlassButton onClick={() => checkout.buy(listing.id)}>Buy</GlassButton>
     {checkout.dialog}

   1. POST /orders {listingId}   the server reserves the lot for 15 minutes,
                                 works out the amount itself, and says the mode
      409 -> "someone just bought this" (onSold lets the page refresh)
   2a. mode "razorpay":  load Checkout.js, open Razorpay's own window
                         -> its success handler -> POST /payments/verify
                            (the server checks the signature; the browser's word
                             is never enough to mark an order paid)
   2b. mode "simulated": no keys on this server, so our own dialog says so
                         plainly -> POST /payments/simulate (success or failure)
   3. Closing without paying leaves the order "awaiting payment" until the
      hold ends; "Pay now" re-opens it, "Cancel order" releases the lot.
   ========================================================================== */

const CHECKOUT_JS = 'https://checkout.razorpay.com/v1/checkout.js'

export default function useCheckout({ onPaid, onSold, onCancelled } = {}) {
  const toast = useToast()
  // idle | creating | simulated | gateway | unpaid | paying | paid | cancelling
  const [stage, setStage] = useState('idle')
  const [checkout, setCheckout] = useState(null) // CheckoutOut from POST /orders
  const [paidOrder, setPaidOrder] = useState(null)
  const [error, setError] = useState('')
  const [now, setNow] = useState(Date.now())

  // tick once a second while a lot is held for this buyer (the countdown)
  const holding = checkout && ['simulated', 'unpaid', 'gateway', 'paying'].includes(stage)
  useEffect(() => {
    if (!holding) return
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [holding])

  const left = checkout ? countdown(checkout.reservedUntil, now) : null
  const expired = left?.seconds === 0

  async function buy(listingId) {
    setStage('creating')
    setError('')
    setPaidOrder(null)
    try {
      const { data } = await api.post('/orders', { listingId })
      setCheckout(data)
      setNow(Date.now())
      if (data.mode === 'razorpay') openGateway(data)
      else setStage('simulated')
    } catch (err) {
      setStage('idle')
      toast.error(apiError(err))
      if (err.response?.status === 409) onSold?.()
    }
  }

  async function openGateway(data = checkout) {
    setStage('gateway') // our dialog closes: a native <dialog> would sit on top of Razorpay's window
    setError('')
    try {
      await loadScript(CHECKOUT_JS)
    } catch {
      setError("Couldn't load Razorpay. Check your connection and try again.")
      setStage('unpaid')
      return
    }
    const rzp = new window.Razorpay({
      key: data.keyId,
      amount: data.amountPaise,
      currency: data.currency,
      order_id: data.gatewayOrderId,
      name: 'Reweave',
      description: `${data.order.listingCode} · ${data.order.listingTitle}`,
      prefill: data.prefill,
      theme: { color: '#C0362B' },
      // Razorpay hands back { razorpay_order_id, razorpay_payment_id, razorpay_signature }
      handler: (response) => verify(response),
      modal: { ondismiss: () => setStage((s) => (s === 'gateway' ? 'unpaid' : s)) },
    })
    rzp.on('payment.failed', (response) => {
      setError(response.error?.description || 'The payment failed. Nothing was charged; you can try again.')
    })
    rzp.open()
  }

  async function verify(response) {
    setStage('paying')
    try {
      const { data: order } = await api.post('/payments/verify', response)
      finish(order)
    } catch (err) {
      setError(apiError(err))
      setStage('unpaid')
    }
  }

  async function simulate(outcome) {
    setStage('paying')
    setError('')
    try {
      const { data: order } = await api.post('/payments/simulate', { orderId: checkout.order.id, outcome })
      if (order.payment === 'paid') return finish(order)
      setError('The payment failed (simulated). Nothing was charged. You can try again while the lot is held.')
      setStage('simulated')
    } catch (err) {
      setError(apiError(err))
      setStage('simulated')
    }
  }

  function finish(order) {
    setPaidOrder(order)
    setStage('paid')
    onPaid?.(order)
  }

  async function cancelOrder() {
    setStage('cancelling')
    try {
      await api.patch(`/orders/${checkout.order.id}/status`, { status: 'cancelled', note: 'Cancelled by the buyer at checkout' })
      toast.show(`${checkout.order.code} cancelled. The lot is back on sale.`)
      setStage('idle')
      setCheckout(null)
      onCancelled?.()
    } catch (err) {
      setError(apiError(err))
      setStage('unpaid')
    }
  }

  // closing without paying: the order waits, and the buyer is told for how long
  function close() {
    if (stage === 'paid' || !checkout) {
      setStage('idle')
      return
    }
    if (!expired) toast.show(`${checkout.order.code} is not paid yet. The lot stays held for you for ${left.text}.`)
    setStage('idle')
  }

  const order = checkout?.order
  const busy = ['creating', 'paying', 'cancelling'].includes(stage)

  const dialog = (
    <Modal
      open={stage !== 'idle' && stage !== 'gateway'}
      onClose={close}
      dismissable={!busy}
      title={stage === 'paid' ? 'Payment received' : stage === 'creating' ? 'Reserving the lot…' : order ? `Pay for ${order.listingCode}` : 'Checkout'}
    >
      {stage === 'creating' && <p className="text-sm text-muted" role="status">Holding this lot for you and preparing the payment…</p>}

      {order && stage !== 'creating' && stage !== 'paid' && (
        <>
          <div className="checkout-summary">
            <div className="grow">
              <strong>{order.listingTitle}</strong>
              <div className="text-xs text-muted">{kg(order.weightKg)} · {rupees(order.pricePerKg, { decimals: true })}/kg · from {order.factory.name}, {order.factory.city}</div>
            </div>
            <div className="checkout-amount">{rupees(order.amount, { decimals: true })}</div>
          </div>

          {expired ? (
            <div className="notice notice--bad" role="alert">The 15-minute hold has ended, so the lot went back on sale. Open it again to buy it.</div>
          ) : (
            <p className="text-xs text-muted" aria-live="off">
              Held for you for <strong className="tabular">{left?.text}</strong> · {order.code} · pickup and delivery are arranged by Reweave.
            </p>
          )}

          {checkout.mode === 'simulated' && (
            <div className="notice notice--warn">
              <strong>Simulated payment.</strong> This server has no Razorpay keys, so no money moves. With keys set, Razorpay's
              own payment window (UPI, card, netbanking) opens here instead, and the server checks its signature.
            </div>
          )}

          {error && <div className="notice notice--bad" role="alert">{error}</div>}
          {stage === 'paying' && <p className="text-sm" role="status">Confirming your payment with the server…</p>}

          <div className="modal-actions">
            <button type="button" className="btn btn--link" onClick={cancelOrder} disabled={busy}>Cancel order</button>
            <span className="grow" />
            <GlassButton variant="light" size="sm" onClick={close} disabled={busy}>Not now</GlassButton>
            {checkout.mode === 'simulated' ? (
              <GlassButton variant="primary" size="sm" onClick={() => simulate('success')} disabled={busy || expired} autoFocus>
                Pay {rupees(order.amount, { decimals: true })}
              </GlassButton>
            ) : (
              <GlassButton variant="primary" size="sm" onClick={() => openGateway()} disabled={busy || expired} autoFocus>
                Pay now
              </GlassButton>
            )}
          </div>
          {checkout.mode === 'simulated' && (
            <button type="button" className="btn btn--link text-xs" onClick={() => simulate('failure')} disabled={busy || expired}>
              Try the failed-payment path instead
            </button>
          )}
        </>
      )}

      {stage === 'paid' && paidOrder && (
        <>
          <div className="paid-mark" aria-hidden="true">✓</div>
          <p className="text-center">
            <strong>{paidOrder.code}</strong> is paid: {rupees(paidOrder.amount, { decimals: true })}
            {paidOrder.razorpayId && <span className="text-xs text-muted"> · {paidOrder.razorpayId}</span>}
          </p>
          <p className="text-sm text-muted text-center">
            {paidOrder.factory.name} has been told. They hand the lot to the delivery partner, and you can follow every step on the order.
          </p>
          <div className="modal-actions">
            <GlassButton variant="light" size="sm" onClick={close}>Keep browsing</GlassButton>
            <GlassButton as="link" to={`/buyer/orders/${paidOrder.id}`} variant="primary" size="sm">View order</GlassButton>
          </div>
        </>
      )}
    </Modal>
  )

  return { buy, dialog, stage }
}
