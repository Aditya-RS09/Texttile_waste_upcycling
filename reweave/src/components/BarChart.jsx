/* ==========================================================================
   BarChart.jsx  —  A TINY CHART MADE OF PLAIN DIVS
   --------------------------------------------------------------------------
   No chart library needed. Each bar is a <div> whose HEIGHT is a percentage
   of the biggest value in the list.

     <BarChart data={[{ label: 'Apr', value: 120 }, ...]} suffix=" kg" />

   The last bar is highlighted red so "this month" stands out.
   ========================================================================== */

export default function BarChart({ data, suffix = '' }) {
  // the tallest bar becomes 100%; every other bar is measured against it
  const max = Math.max(...data.map((d) => d.value)) || 1

  return (
    <div>
      <div className="chart">
        {data.map((d, i) => {
          const heightPercent = (d.value / max) * 100
          const isLast = i === data.length - 1

          return (
            <div className="chart-col" key={d.label} title={`${d.label}: ${d.value}${suffix}`}>
              <span className="text-xs text-muted">{d.value}</span>
              <div
                className={'chart-bar' + (isLast ? ' chart-bar--strong' : '')}
                style={{ height: heightPercent + '%' }}
              />
            </div>
          )
        })}
      </div>

      {/* the month labels under the bars */}
      <div className="row mt-2" style={{ gap: 'var(--s3)' }}>
        {data.map((d) => (
          <div key={d.label} className="grow text-center text-xs text-muted">
            {d.label}
          </div>
        ))}
      </div>
    </div>
  )
}
