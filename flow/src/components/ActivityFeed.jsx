import { timeAgo } from '../lib/format.js'

/* "Recent activity": the newest notifications for this user, as the API
   returns them from /seller/activity or /buyer/activity. */
export default function ActivityFeed({ items }) {
  if (!items.length) return <p className="text-sm text-muted">Nothing yet. Activity on your lots and orders shows up here.</p>
  return (
    <ul className="col" style={{ gap: 'var(--s4)' }}>
      {items.map((a, i) => (
        <li className="row-top" key={i}>
          <span style={{ fontSize: 16 }} aria-hidden="true">{a.icon}</span>
          <div className="grow">
            <div className="text-sm" style={{ fontWeight: 500 }}>{a.text}</div>
            <div className="text-xs text-muted">
              {a.meta && <>{a.meta} · </>}
              <time dateTime={a.time}>{timeAgo(a.time)}</time>
            </div>
          </div>
        </li>
      ))}
    </ul>
  )
}
