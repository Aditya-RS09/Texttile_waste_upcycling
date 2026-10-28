import { useAuth } from '../context/AuthContext.jsx'
import Badge from '../components/Badge.jsx'

/* The admin's landing page. Admins verify garment units and move paid orders
   through pickup -> in transit -> delivered (the simulated delivery partner).
   Those tools are added here once the orders backend exists (Phases 4 and 10). */
export default function AdminHome() {
  const { user } = useAuth()

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Admin</span>
          <h2>Welcome, {user.name}</h2>
          <p className="text-sm text-muted">
            {user.email} · {user.city}
            {user.verified && <> · <Badge tone="ok" dot>Verified</Badge></>}
          </p>
        </div>
      </div>

      <div className="card">
        <h4 className="card-title mb-4">What admins do on Reweave</h4>
        <ul className="col" style={{ gap: 'var(--s3)' }}>
          <li className="row-top">
            <span aria-hidden="true">✓</span>
            <span>Verify garment units: check the GST number and pickup address, then give them the Verified badge.</span>
          </li>
          <li className="row-top">
            <span aria-hidden="true">🚚</span>
            <span>Coordinate delivery: move paid orders from picked up to in transit to delivered.</span>
          </li>
          <li className="row-top">
            <span aria-hidden="true">↺</span>
            <span>Handle refunds when an order can't be completed.</span>
          </li>
        </ul>
        <p className="text-xs text-muted mt-4">
          Unit verification and delivery controls appear on this page as soon as the orders system is switched on.
        </p>
      </div>
    </>
  )
}
