/* Previous / next for any paged API list ({ page, pages } from the response). */
export default function Pager({ page, pages, onPage }) {
  if (!pages || pages <= 1) return null
  return (
    <nav className="pager" aria-label="Pages">
      <button type="button" className="btn btn--sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
        ← Previous
      </button>
      <span className="text-sm text-muted" aria-live="polite">
        Page {page} of {pages}
      </span>
      <button type="button" className="btn btn--sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>
        Next →
      </button>
    </nav>
  )
}
