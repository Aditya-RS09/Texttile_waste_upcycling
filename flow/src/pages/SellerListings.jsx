import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'

import api, { apiError } from '../api/client.js'
import useApi from '../hooks/useApi.js'
import { useToast } from '../components/Toast.jsx'
import GlassButton from '../components/GlassButton.jsx'
import ListingCard from '../components/ListingCard.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import StateView from '../components/StateView.jsx'
import Pager from '../components/Pager.jsx'

/* ==========================================================================
   SellerListings.jsx  —  MY LISTINGS  (/seller/listings?status=&q=&page=)
   --------------------------------------------------------------------------
   GET /listings/mine. The tab, search and page live in the URL, so a
   refresh, the back button or a shared link shows the same view.
   Card buttons depend on the lot's state (the API enforces the same rules):
     draft      -> Edit · Publish · Withdraw
     live       -> Edit · Withdraw
     reserved / sold / withdrawn -> nothing to change
   ========================================================================== */

const TABS = [
  { value: '', label: 'All' },
  { value: 'live', label: 'Live' },
  { value: 'draft', label: 'Drafts' },
  { value: 'reserved', label: 'Reserved' },
  { value: 'sold', label: 'Sold' },
  { value: 'withdrawn', label: 'Withdrawn' },
]

const EMPTY = {
  '': ['No listings yet', 'Post your first lot in under a minute.'],
  live: ['Nothing live right now', 'Publish a draft or post new scrap.'],
  draft: ['No drafts', 'Drafts you save while posting show up here.'],
  reserved: ['Nothing reserved', "A lot is reserved while a buyer is paying for it."],
  sold: ['Nothing sold yet', 'Sold lots and their orders show up here.'],
  withdrawn: ['Nothing withdrawn', 'Lots you take off the market show up here.'],
}

export default function SellerListings() {
  const toast = useToast()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const status = params.get('status') ?? ''
  const q = params.get('q') ?? ''
  const page = Number(params.get('page')) || 1

  const { data, error, loading, reload } = useApi('/listings/mine', {
    status: status || undefined, q: q || undefined, page, pageSize: 12,
  })

  const [toWithdraw, setToWithdraw] = useState(null)
  const [busyId, setBusyId] = useState(null)

  // change one URL parameter; any filter change goes back to page 1
  function setParam(key, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setParams(next)
  }

  async function withdraw() {
    const lot = toWithdraw
    setBusyId(lot.id)
    try {
      await api.delete(`/listings/${lot.id}`)
      toast.success(`${lot.code} withdrawn. Buyers can't see it any more.`)
      setToWithdraw(null)
      reload()
    } catch (err) {
      toast.error(apiError(err))
    } finally {
      setBusyId(null)
    }
  }

  async function publishDraft(lot) {
    setBusyId(lot.id)
    try {
      await api.patch(`/listings/${lot.id}`, { status: 'live' })
      toast.success(`${lot.code} is live. Matching buyers have been told.`)
      reload()
    } catch (err) {
      toast.error(apiError(err))
    } finally {
      setBusyId(null)
    }
  }

  function actionsFor(lot) {
    const editable = lot.status === 'draft' || lot.status === 'live'
    if (!editable) return null
    const busy = busyId === lot.id
    return (
      <div className="row">
        <GlassButton as="link" to={`/seller/listings/${lot.id}/edit`} variant="light" size="sm">Edit</GlassButton>
        {lot.status === 'draft' && (
          <GlassButton variant="primary" size="sm" onClick={() => publishDraft(lot)} disabled={busy}>Publish</GlassButton>
        )}
        <button type="button" className="btn btn--sm" onClick={() => setToWithdraw(lot)} disabled={busy} aria-label={`Withdraw ${lot.code}`}>
          Withdraw
        </button>
      </div>
    )
  }

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">My listings</span>
          <h2>Your lots</h2>
          <p className="text-sm text-muted">
            {data ? `${data.total} ${data.total === 1 ? 'lot' : 'lots'}` : 'Loading…'}
            {q && <> matching “{q}” · <button type="button" className="btn btn--link" onClick={() => setParam('q', '')}>clear search</button></>}
          </p>
        </div>
        <div className="row wrap">
          {/* the same search as the top bar, which is hidden on phones */}
          <form role="search" className="filters-search" onSubmit={(e) => { e.preventDefault(); setParam('q', new FormData(e.target).get('q').trim()) }}>
            <label className="sr-only" htmlFor="mine-q">Search your lots</label>
            <input id="mine-q" name="q" className="input" type="search" placeholder="Search your lots…" defaultValue={q} key={q} />
            <button type="submit" className="btn">Search</button>
          </form>
          <GlassButton as="link" to="/seller/post" variant="primary">＋ Post scrap</GlassButton>
        </div>
      </div>

      <div className="tabs tabs--scroll" role="tablist" aria-label="Filter by status">
        {TABS.map((t) => (
          <button key={t.value} type="button" role="tab" aria-selected={status === t.value}
            className={'tab' + (status === t.value ? ' active' : '')} onClick={() => setParam('status', t.value)}>
            {t.label}
          </button>
        ))}
      </div>

      {loading && !data ? (
        <StateView status="loading" rows={4} label="Loading your listings…" />
      ) : error ? (
        <StateView status="error" message={error} onAction={reload} />
      ) : data.items.length === 0 ? (
        <StateView status="empty" icon="▤" title={q ? 'No lots match that search' : EMPTY[status]?.[0]}
          message={q ? 'Try another word, or clear the search.' : EMPTY[status]?.[1]}
          actionLabel="Post scrap" onAction={() => navigate('/seller/post')} />
      ) : (
        <>
          <div className={'grid-3' + (loading ? ' is-refreshing' : '')}>
            {data.items.map((lot) => (
              <ListingCard key={lot.id} listing={lot}
                to={lot.status === 'draft' || lot.status === 'live' ? `/seller/listings/${lot.id}/edit` : undefined}
                action={actionsFor(lot)}
                extra={<div className="text-xs text-muted">{lot.views} views · {lot.saves} saves · posted {lot.postedOn}</div>} />
            ))}
          </div>
          <Pager page={data.page} pages={data.pages} onPage={(p) => setParam('page', String(p))} />
        </>
      )}

      <ConfirmDialog
        open={Boolean(toWithdraw)}
        title={toWithdraw ? `Withdraw ${toWithdraw.code}?` : ''}
        message="Buyers won't see this lot any more. It stays in your history, and you can post it again any time."
        confirmLabel="Withdraw lot"
        danger
        busy={Boolean(busyId)}
        onConfirm={withdraw}
        onCancel={() => setToWithdraw(null)}
      />
    </>
  )
}
