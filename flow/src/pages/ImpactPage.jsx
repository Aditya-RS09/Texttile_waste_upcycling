import { Link } from 'react-router-dom'

import useApi from '../hooks/useApi.js'
import BarChart from '../components/BarChart.jsx'
import StatCard from '../components/StatCard.jsx'
import StateView from '../components/StateView.jsx'
import { DASH, date, kg, rupees } from '../lib/format.js'

/* ==========================================================================
   ImpactPage.jsx  —  IMPACT  (/seller/impact, /buyer/impact)
   --------------------------------------------------------------------------
   GET /impact: built only from impact records, exactly one per delivered
   order, written by the server at delivery. Nothing here is an estimate
   typed into the page.
   CO₂ and "saved vs new fabric" need per-fibre reference factors with a
   cited source; until those are filled in the API sends null and this page
   says so instead of showing a made-up number.
   ========================================================================== */
export default function ImpactPage({ role }) {
  const { data, error, loading, reload } = useApi('/impact')

  if (loading && !data) return <StateView status="loading" rows={6} label="Loading your impact…" />
  if (error) return <StateView status="error" message={error} onAction={reload} />

  const maxFibre = Math.max(1, ...data.byFibre.map((f) => f.kg))
  const factorsMissing = data.co2AvoidedKg == null

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Impact</span>
          <h2>{role === 'seller' ? 'Fabric you kept out of landfill' : 'Fabric you gave a second life'}</h2>
          <p className="text-sm text-muted">Counted from delivered orders only · supports UN SDG 12 (responsible consumption) and SDG 8 (decent work)</p>
        </div>
      </div>

      <div className="grid-4">
        <StatCard icon="⚖" value={kg(data.kgDiverted)} label="Textile waste diverted" />
        <StatCard icon="📦" value={data.deliveredOrders} label="Delivered orders" />
        <StatCard icon="🌱" value={data.co2AvoidedKg == null ? DASH : kg(data.co2AvoidedKg)} label="CO₂ avoided" />
        {role === 'seller' ? (
          <StatCard icon="₹" value={rupees(data.earnedRupees, { decimals: true })} label="Earned from scrap" />
        ) : (
          <StatCard icon="₹" value={data.buyerSavedRupees == null ? DASH : rupees(data.buyerSavedRupees)} label="Saved vs buying new" />
        )}
      </div>

      {factorsMissing && (
        <div className="notice mt-4">
          CO₂ and savings show “—” until each fibre's CO₂ factor and new-fabric price are filled in from a cited source
          (the <code>reference_prices</code> table). We don't show estimates without one.
        </div>
      )}

      {data.deliveredOrders === 0 ? (
        <div className="mt-5">
          <StateView status="empty" icon="🌱" title="No delivered orders yet"
            message={role === 'seller' ? 'Your impact starts counting when your first sold lot is delivered.' : 'Your impact starts counting when your first order is delivered.'} />
        </div>
      ) : (
        <>
          <div className="grid-2 mt-5">
            <div className="card">
              <h4 className="card-title">Kilograms diverted per month</h4>
              <p className="text-xs text-muted mb-5">by delivery date, last 6 months</p>
              <BarChart data={data.byMonth} suffix=" kg" />
            </div>
            <div className="card">
              <h4 className="card-title mb-4">By fibre</h4>
              <ul className="col">
                {data.byFibre.map((f) => (
                  <li key={f.fibre}>
                    <div className="row-between text-sm"><span>{f.fibre}</span><span className="text-muted">{kg(f.kg)} · {f.orders} {f.orders === 1 ? 'order' : 'orders'}</span></div>
                    <div className="progress mt-2"><div className="progress-fill progress-fill--ok" style={{ width: `${(f.kg / maxFibre) * 100}%` }} /></div>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="card card--flush mt-5">
            <div className="card-head"><h4 className="card-title">Impact records</h4><span className="text-xs text-muted">one per delivered order</span></div>
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr><th>Order</th><th>Lot</th><th>Fibre</th><th>Delivered</th><th style={{ textAlign: 'right' }}>Kg</th><th style={{ textAlign: 'right' }}>CO₂</th>
                    <th style={{ textAlign: 'right' }}>{role === 'seller' ? 'Earned' : 'Saved'}</th></tr>
                </thead>
                <tbody>
                  {data.records.map((r) => (
                    <tr key={r.orderCode}>
                      <td><Link to={`/${role}/orders/${r.orderId}`} style={{ fontWeight: 600 }}>{r.orderCode}</Link></td>
                      <td>{r.listingTitle}</td>
                      <td>{r.fibre}</td>
                      <td>{date(r.deliveredOn)}</td>
                      <td style={{ textAlign: 'right' }}>{kg(r.kg)}</td>
                      <td style={{ textAlign: 'right' }}>{r.co2Kg == null ? DASH : kg(r.co2Kg)}</td>
                      <td style={{ textAlign: 'right', fontWeight: 600 }}>
                        {role === 'seller' ? rupees(r.earnedRupees, { decimals: true }) : r.buyerSavedRupees == null ? DASH : rupees(r.buyerSavedRupees)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </>
  )
}
