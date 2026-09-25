export default function StatCard({ icon, value, label, delta, down = false }) {
  return (
    <div className="card card--pad-sm stat">
      <div className="stat-top">
        <div className="stat-icon">{icon}</div>
        {delta && (
          <span className={'stat-delta' + (down ? ' stat-delta--down' : '')}>
            {delta}
          </span>
        )}
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  )
}
