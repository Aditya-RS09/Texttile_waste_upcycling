import { Link } from 'react-router-dom'
import Badge from './Badge.jsx'
import { mediaUrl } from '../api/client.js'
import PhotoImage from './PhotoImage.jsx'
import { date, kg, rupees } from '../lib/format.js'
import { ORDER_STATUS, PAYMENT_STATUS, label } from '../lib/labels.js'

/* ==========================================================================
   OrderList.jsx  —  ORDERS AS ROWS (a table on desktop, cards on a phone)
   --------------------------------------------------------------------------
   One markup for both sizes: CSS grid lays each row out in columns, and
   under 660 px the same cells stack into a card. Each row links to the
   order's detail page for this role.
     seller: shows the buyer and "your payout"
     buyer:  shows the factory and the amount paid
     admin:  shows both parties and the amount
   ========================================================================== */
export default function OrderList({ orders, role }) {
  const base = `/${role}/orders`
  return (
    <ul className="orders" aria-label="Orders">
      <li className="orders-head" aria-hidden="true">
        <span>Order</span>
        <span>Fabric</span>
        <span>{role === 'seller' ? 'Buyer' : role === 'buyer' ? 'From' : 'Buyer → Seller'}</span>
        <span>Payment</span>
        <span>Status</span>
        <span className="num">{role === 'seller' ? 'Your payout' : 'Amount'}</span>
      </li>
      {orders.map((o) => {
        const status = label(ORDER_STATUS, o.status)
        const payment = label(PAYMENT_STATUS, o.payment)
        const thumb = mediaUrl(o.thumbUrl)
        return (
          <li key={o.id} className="orders-row">
            <span className="orders-code">
              <Link to={`${base}/${o.id}`} className="stretched">{o.code}</Link>
              <span className="text-xs text-muted">{date(o.placedOn)}</span>
            </span>
            <span className="row orders-lot">
              <span className="orders-swatch" style={{ background: o.swatch ?? 'var(--line)' }}>
                <PhotoImage src={thumb} alt="" loading="lazy" />
              </span>
              <span className="grow">
                <span className="orders-title">{o.listingTitle}</span>
                <span className="text-xs text-muted">{o.listingCode} · {kg(o.weightKg)}</span>
              </span>
            </span>
            <span className="text-sm text-muted">
              {role === 'seller' ? o.buyer.name : role === 'buyer' ? o.factory.name : `${o.buyer.name} → ${o.factory.name}`}
            </span>
            <span><Badge tone={payment.tone} dot>{payment.text}</Badge></span>
            <span>
              <Badge tone={status.tone}>{status.text}</Badge>
              {o.needsRefund && <> <Badge tone="bad">Refund needed</Badge></>}
            </span>
            <span className="num orders-money">{rupees(role === 'seller' ? o.payout : o.amount, { decimals: true })}</span>
          </li>
        )
      })}
    </ul>
  )
}
