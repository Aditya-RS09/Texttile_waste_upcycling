import GlassButton from './GlassButton.jsx'

/* ==========================================================================
   StateView.jsx  —  THE THREE "NOT THE NORMAL CONTENT" STATES
   --------------------------------------------------------------------------
   Every list or page that loads data shows one of these instead of its
   content (ui-ux-brief: loading / empty / error, never a blank box):

     <StateView status="loading" />
     <StateView status="empty" icon="▤" title="No listings yet"
                message="Post your first lot in under a minute."
                actionLabel="Post scrap" onAction={() => navigate('/seller/post')} />
     <StateView status="error" message={apiError(err)} onAction={reload} />
   ========================================================================== */

export default function StateView({
  status,
  title,
  message,
  label = 'Loading…',   // read by screen readers while loading
  icon,
  actionLabel,
  onAction,
  rows = 3,             // skeleton lines while loading
  full = false,         // fill the screen (used before the dashboard shell exists)
}) {
  const className = `state state--${status}` + (full ? ' state--full' : '')

  if (status === 'loading') {
    return (
      <div className={className} role="status" aria-live="polite">
        <span className="sr-only">{label}</span>
        {Array.from({ length: rows }, (_, i) => (
          <div key={i} className="skeleton" style={{ width: `${92 - i * 17}%` }} />
        ))}
      </div>
    )
  }

  const isError = status === 'error'
  return (
    <div className={className} role={isError ? 'alert' : undefined}>
      <div className="state-icon" aria-hidden="true">{icon ?? (isError ? '⚠' : '◌')}</div>
      <p className="state-title">{title ?? (isError ? "Couldn't load this" : 'Nothing here yet')}</p>
      {message && <p className="state-message">{message}</p>}
      {onAction && (
        <GlassButton variant={isError ? 'light' : 'primary'} size="sm" onClick={onAction}>
          {actionLabel ?? (isError ? 'Try again' : 'Continue')}
        </GlassButton>
      )}
    </div>
  )
}
