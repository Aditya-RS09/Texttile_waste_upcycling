/* One KPI tile. `delta` is the small line top-right:
     green  = growth ("+22% vs last month")      (default)
     down   = a drop, in red
     muted  = plain context ("of 12 AI drafts · target 85%"), no judgement colour */
export default function StatCard({ icon, value, label, delta, down = false, muted = false }) {
  return (
    <div className="card card--pad-sm stat">
      <div className="stat-top">
        <div className="stat-icon" aria-hidden="true">{icon}</div>
        {delta && (
          <span className={'stat-delta' + (down ? ' stat-delta--down' : '') + (muted ? ' stat-delta--muted' : '')}>
            {delta}
          </span>
        )}
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  )
}
