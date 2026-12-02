import { useEffect, useRef, useState } from 'react'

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
const CONFIRMATION_CHECKS = 8

export function isConfirmingPayment(order) {
  return order?.status === 'placed' && !order.allowedActions.includes('cancelled')
}

export default function useCheckout({ onPaid, onSold, onCancelled } = {}) {
  const toast = useToast()
  // idle | creating | simulated | gateway | unpaid | paying | confirming | settled | paid | cancelling
  const [stage, setStage] = useState('idle')
  const [checkout, setCheckout] = useState(null) // CheckoutOut from POST /orders
  const [paidOrder, setPaidOrder] = useState(null)
  const [error, setError] = useState('')
  const [now, setNow] = useState(Date.now())
  const [confirmationCheck, setConfirmationCheck] = useState(0)
  const [checking, setChecking] = useState(false)
  const confirmation = useRef(null)
  const pendingId = checkout?.order.id

  // tick once a second while a lot is held for this buyer (the countdown)
  const holding = checkout && ['simulated', 'unpaid', 'gateway', 'paying'].includes(stage)
  useEffect(() => {
    if (!holding) return
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [holding])

  const left = checkout ? countdown(checkout.reservedUntil, now) : null
  const expired = left?.seconds === 0
  const demo = checkout?.mode === 'simulated'

  // Recheck the known payment without opening another checkout while capture is pending.
  useEffect(() => {
    if (stage !== 'confirming' || !pendingId) return
    const controller = new AbortController()
    const options = { signal: controller.signal, timeout: 7000 }
    let timer
    let remaining = CONFIRMATION_CHECKS
    setChecking(true)
    setError('')

    async function check() {
      try {
        const callback = confirmation.current?.response
        const result = callback
          ? await api.post('/payments/verify', callback, options)
          : await api.get(`/orders/${pendingId}`, options)
        if (controller.signal.aborted) return
        confirmation.current.response = null
        const order = result.data
        if (order.needsRefund || order.status === 'refunded') {
          confirmation.current = null
          setStage('settled')
          setError('See My orders for the refund status.')
          onCancelled?.()
          return
        }
        if (order.payment === 'paid') {
          confirmation.current = null
          setPaidOrder(order)
          setStage('paid')
          onPaid?.(order)
          return
        }
        if (order.status === 'placed' && !isConfirmingPayment(order)) {
          confirmation.current = null
          setStage('unpaid')
          setError('Payment was not captured. You can try again while the lot is held.')
          return
        }
      } catch (err) {
        if (controller.signal.aborted) return
        if (err.response?.status === 409) confirmation.current.response = null
        if (err.response?.status === 400 || err.response?.status === 404) {
          setStage('settled')
          setError(apiError(err))
          return
        }
      }
      if (--remaining > 0) timer = setTimeout(check, 2000)
      else setChecking(false)
    }

    timer = setTimeout(check, 1000)
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [stage, pendingId, confirmationCheck, onPaid, onCancelled])

  async function buy(listingId) {
    setStage('creating')
    setError('')
    setPaidOrder(null)
    try {
      const { data } = await api.post('/orders', { listingId })
      setCheckout(data)
      setNow(Date.now())
      if (data.mode === 'simulated') {
        confirmation.current = null
        setStage('simulated')
      } else if (isConfirmingPayment(data.order) || confirmation.current?.orderId === data.order.id) {
        confirmation.current ??= { orderId: data.order.id, response: null }
        setStage('confirming')
      } else {
        confirmation.current = null
        openGateway(data)
      }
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
      const rzp = new window.Razorpay({
        key: data.keyId,
        amount: data.amountPaise,
        currency: data.currency,
        order_id: data.gatewayOrderId,
        name: 'Reweave',
        description: `${data.order.listingCode} · ${data.order.listingTitle}`,
        prefill: data.prefill,
        theme: { color: '#C0362B' },
        handler: (response) => {
          confirmation.current = { orderId: data.order.id, response }
          setStage('confirming')
        },
        modal: { ondismiss: () => setStage((s) => (s === 'gateway' ? 'unpaid' : s)) },
      })
      rzp.on('payment.failed', (response) => {
        setError(response.error?.description || 'The payment failed. Check your order before trying again.')
      })
      rzp.open()
    } catch {
      setError("Couldn't open Razorpay. Check your connection and try again.")
      setStage('unpaid')
    }
  }

  async function simulate(outcome) {
    setStage('paying')
    setError('')
    try {
      const { data: order } = await api.post('/payments/simulate', { orderId: checkout.order.id, outcome })
      if (order.payment === 'paid') return finish(order)
      setError('Demo payment declined. You can try again while the lot is held.')
      setStage('simulated')
    } catch (err) {
      setError(apiError(err))
      if (err.response?.status === 409) {
        setStage('settled')
        onCancelled?.()
      } else {
        setStage('simulated')
      }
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
    if (['paid', 'confirming', 'settled'].includes(stage) || !checkout) {
      if (stage === 'confirming') onCancelled?.()
      setStage('idle')
      return
    }
    if (!expired) toast.show(`${checkout.order.code} is not paid yet. The lot stays held for you for ${left.text}.`)
    setStage('idle')
  }

  const order = checkout?.order
  const busy = ['creating', 'paying', 'cancelling'].includes(stage)
  const title = {
    paid: demo ? 'Demo payment complete' : 'Payment received',
    confirming: 'Confirming payment',
    settled: 'Payment status',
    creating: 'Reserving the lot…',
  }[stage] ?? (order ? `${demo ? 'Demo checkout' : 'Pay'} for ${order.listingCode}` : 'Checkout')

  const dialog = (
    <Modal
      open={stage !== 'idle' && stage !== 'gateway'}
      onClose={close}
      dismissable={!busy}
      title={title}
    >
      {stage === 'creating' && <p className="text-sm text-muted" role="status">Holding this lot for you and preparing the payment…</p>}

      {order && ['confirming', 'settled'].includes(stage) && (
        <>
          <p className="text-sm" role="status">
            {stage === 'settled' ? error : checking
              ? 'Checking whether Razorpay captured the payment…'
              : 'Payment is still being confirmed. Check again here or from My orders before retrying.'}
          </p>
          <div className="modal-actions">
            <GlassButton variant="light" size="sm" onClick={close}>Close</GlassButton>
            {stage === 'confirming' && !checking && (
              <GlassButton size="sm" onClick={() => setConfirmationCheck((count) => count + 1)}>Check again</GlassButton>
            )}
          </div>
        </>
      )}

      {order && ['simulated', 'unpaid', 'paying', 'cancelling'].includes(stage) && (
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

          {demo && (
            <div className="notice notice--warn">
              <strong>Demo mode.</strong> Try a successful payment or a decline. No money is charged.
            </div>
          )}

          {error && <div className="notice notice--bad" role="alert">{error}</div>}
          {stage === 'paying' && <p className="text-sm" role="status">Confirming demo payment…</p>}

          <div className="modal-actions">
            <button type="button" className="btn btn--link" onClick={cancelOrder} disabled={busy}>Cancel order</button>
            <span className="grow" />
            <GlassButton variant="light" size="sm" onClick={close} disabled={busy}>Not now</GlassButton>
            {demo ? (
              <GlassButton variant="primary" size="sm" onClick={() => simulate('success')} disabled={busy || expired} autoFocus>
                Simulate payment · {rupees(order.amount, { decimals: true })}
              </GlassButton>
            ) : (
              <GlassButton variant="primary" size="sm" onClick={() => openGateway()} disabled={busy || expired} autoFocus>
                Pay now
              </GlassButton>
            )}
          </div>
          {demo && (
            <button type="button" className="btn btn--link text-xs" onClick={() => simulate('failure')} disabled={busy || expired}>
              Simulate decline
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
            {demo
              ? `No money was charged. ${paidOrder.factory.name} was notified and the demo order is ready for pickup.`
              : `${paidOrder.factory.name} has been told. They hand the lot to the delivery partner, and you can follow every step on the order.`}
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
