import { useState } from 'react'
import { Link } from 'react-router-dom'

import api, { apiError } from '../api/client.js'
import useApi from '../hooks/useApi.js'
import { useToast } from './Toast.jsx'
import GlassButton from './GlassButton.jsx'
import ListingCard from './ListingCard.jsx'
import StateView from './StateView.jsx'

/* ==========================================================================
   MatchedLots.jsx  —  "MATCHED FOR YOU" ON THE BUYER DASHBOARD
   --------------------------------------------------------------------------
   GET /listings/matched: live lots scored against this buyer's interests,
   business type and state (backend/app/services/matching.py), each with the
   reasons it matched. 👍 / 👎 -> POST /listings/{id}/match-feedback, which is
   what the "% of matches rated useful" number on the dashboard is built from.
   ========================================================================== */
export default function MatchedLots({ limit = 3, onRated }) {
  const toast = useToast()
  const { data, error, loading, reload, setData } = useApi('/listings/matched', { limit })
  const [busy, setBusy] = useState(null)

  async function rate(lot, useful) {
    setBusy(lot.id)
    try {
      const { data: res } = await api.post(`/listings/${lot.id}/match-feedback`, { useful })
      setData((d) => ({ ...d, items: d.items.map((l) => (l.id === lot.id ? { ...l, myFeedback: res.useful } : l)) }))
      onRated?.(res.matchAccuracy)
      toast.show('Thanks, that improves your matches.')
    } catch (err) {
      toast.error(apiError(err))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="card card--flush">
      <div className="card-head">
        <div>
          <h4 className="card-title">Matched for you</h4>
          <p className="text-xs text-muted">
            {!data ? '…' : data.fallback || !data.basedOn.length
              ? 'Newest lots. Add interests in Settings to get matches.'
              : `Based on ${data.basedOn.join(' · ')}`}
          </p>
        </div>
        <Link to="/buyer/browse" className="btn btn--link">See all →</Link>
      </div>
      <div className="card-body">
        {loading && !data ? (
          <StateView status="loading" rows={2} />
        ) : error ? (
          <StateView status="error" message={error} onAction={reload} />
        ) : data.items.length === 0 ? (
          <StateView status="empty" icon="⌕" title="No live lots right now" message="New lots are posted every day." />
        ) : (
          <div className="grid-3">
            {data.items.map((lot) => (
              <ListingCard
                key={lot.id}
                listing={lot}
                showFactory
                to={`/buyer/listings/${lot.id}`}
                action={<GlassButton as="link" to={`/buyer/listings/${lot.id}`} variant="primary" size="sm">Buy</GlassButton>}
                extra={!data.fallback && (
                  <div className="match">
                    <div className="text-xs">
                      <strong>{Math.round(lot.matchScore * 100)}% match</strong>
                      {lot.matchReasons.length > 0 && <span className="text-muted"> · {lot.matchReasons.join(', ')}</span>}
                    </div>
                    <div className="row" role="group" aria-label={`Was ${lot.code} a useful match?`}>
                      <span className="text-xs text-muted">Useful?</span>
                      <button type="button" className={'rate' + (lot.myFeedback === true ? ' rate--on' : '')}
                        aria-pressed={lot.myFeedback === true} disabled={busy === lot.id} onClick={() => rate(lot, true)}>
                        👍<span className="sr-only"> Yes</span>
                      </button>
                      <button type="button" className={'rate' + (lot.myFeedback === false ? ' rate--on' : '')}
                        aria-pressed={lot.myFeedback === false} disabled={busy === lot.id} onClick={() => rate(lot, false)}>
                        👎<span className="sr-only"> No</span>
                      </button>
                    </div>
                  </div>
                )}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
