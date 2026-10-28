import { useSearchParams } from 'react-router-dom'

import useApi from '../hooks/useApi.js'
import OrderList from '../components/OrderList.jsx'
import StateView from '../components/StateView.jsx'
import Pager from '../components/Pager.jsx'
import GlassButton from '../components/GlassButton.jsx'

/* ==========================================================================
   OrdersPage.jsx  —  ORDERS FOR ANY ROLE  (/seller/orders, /buyer/orders, /admin/orders)
   --------------------------------------------------------------------------
   GET /orders?status=&page= returns only what this user may see (the API
   scopes it: a seller's sales, a buyer's purchases, everything for an admin).
   The status tab and page live in the URL.
   ========================================================================== */

const TABS = [
  { value: '', label: 'All' },
  { value: 'placed', label: 'Awaiting payment' },
  { value: 'paid', label: 'Paid' },
  { value: 'picked_up', label: 'Picked up' },
  { value: 'in_transit', label: 'In transit' },
  { value: 'delivered', label: 'Delivered' },
  { value: 'cancelled', label: 'Cancelled' },
  { value: 'refunded', label: 'Refunded' },
]

const COPY = {
  seller: { eyebrow: 'Orders', title: 'Orders received', empty: 'When a buyer pays for one of your lots, the order shows up here.' },
  buyer: { eyebrow: 'My orders', title: 'Your purchases', empty: 'Lots you buy show up here, with every step from payment to delivery.' },
  admin: { eyebrow: 'Admin · orders', title: 'All orders', empty: 'Orders appear here as soon as a buyer places one.' },
}

export default function OrdersPage({ role }) {
  const [params, setParams] = useSearchParams()
  const status = params.get('status') ?? ''
  const page = Number(params.get('page')) || 1
  const { data, error, loading, reload } = useApi('/orders', { status: status || undefined, page, pageSize: 20 })
  const copy = COPY[role]

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">{copy.eyebrow}</span>
          <h2>{copy.title}</h2>
          <p className="text-sm text-muted">{data ? `${data.total} ${data.total === 1 ? 'order' : 'orders'}` : 'Loading…'}</p>
        </div>
        {role === 'buyer' && <GlassButton as="link" to="/buyer/browse" variant="light">⌕ Browse fabric</GlassButton>}
      </div>

      <div className="tabs tabs--scroll" role="tablist" aria-label="Filter by status">
        {TABS.map((t) => (
          <button key={t.value} type="button" role="tab" aria-selected={status === t.value}
            className={'tab' + (status === t.value ? ' active' : '')}
            onClick={() => setParams(t.value ? { status: t.value } : {})}>
            {t.label}
          </button>
        ))}
      </div>

      {loading && !data ? (
        <StateView status="loading" rows={5} label="Loading orders…" />
      ) : error ? (
        <StateView status="error" message={error} onAction={reload} />
      ) : data.items.length === 0 ? (
        <StateView status="empty" icon="↻" title={status ? 'No orders with this status' : 'No orders yet'} message={copy.empty} />
      ) : (
        <div className={'card card--flush' + (loading ? ' is-refreshing' : '')}>
          <OrderList orders={data.items} role={role} />
        </div>
      )}
      {data && (
        <Pager page={data.page} pages={data.pages}
          onPage={(p) => setParams({ ...(status ? { status } : {}), page: String(p) })} />
      )}
    </>
  )
}
