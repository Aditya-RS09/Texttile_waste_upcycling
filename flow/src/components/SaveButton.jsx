import { useState } from 'react'
import api, { apiError } from '../api/client.js'
import { useToast } from './Toast.jsx'

/* ♡ / ♥ on a lot (buyers only). POST or DELETE /listings/{id}/save.
   Flips at once and puts it back if the server says no. `onChange` gets
   the server's answer ({ saved, saves }) so the parent can update counts. */
export default function SaveButton({ listing, onChange, withLabel = false }) {
  const toast = useToast()
  const [saved, setSaved] = useState(Boolean(listing.isSaved))
  const [busy, setBusy] = useState(false)

  async function toggle() {
    const next = !saved
    setSaved(next)
    setBusy(true)
    try {
      const { data } = next
        ? await api.post(`/listings/${listing.id}/save`)
        : await api.delete(`/listings/${listing.id}/save`)
      setSaved(data.saved)
      onChange?.(data)
    } catch (err) {
      setSaved(!next)
      toast.error(apiError(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <button
      type="button"
      className={'save-btn' + (saved ? ' save-btn--on' : '') + (withLabel ? ' save-btn--label' : '')}
      onClick={toggle}
      disabled={busy}
      aria-pressed={saved}
      aria-label={withLabel ? undefined : saved ? `Remove ${listing.code} from saved lots` : `Save ${listing.code}`}
      title={saved ? 'Saved — click to remove' : 'Save for later'}
    >
      <span aria-hidden="true">{saved ? '♥' : '♡'}</span>
      {withLabel && <span>{saved ? 'Saved' : 'Save'}</span>}
    </button>
  )
}
