import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import useApi from '../hooks/useApi.js'
import ListingCard from '../components/ListingCard.jsx'
import SaveButton from '../components/SaveButton.jsx'
import StateView from '../components/StateView.jsx'
import Pager from '../components/Pager.jsx'
import { FIBRES, GRADES, GRADE_HINT, WEIGHT_CLASSES } from '../lib/labels.js'

/* ==========================================================================
   BuyerBrowse.jsx  —  BROWSE FABRIC  (/buyer/browse)
   --------------------------------------------------------------------------
   GET /listings?fibre=&weightClass=&grade=&q=&sort=&page=  (live lots only)
   Every filter lives in the URL: refresh, back/forward and the top-bar
   search ("/buyer/browse?q=denim") all just work.
   ========================================================================== */

const SORTS = [
  { value: 'newest', label: 'Newest first' },
  { value: 'price_asc', label: 'Price per kg: low to high' },
  { value: 'price_desc', label: 'Price per kg: high to low' },
  { value: 'heaviest', label: 'Heaviest lot first' },
]
const FILTER_KEYS = ['fibre', 'weightClass', 'grade', 'q']

export default function BuyerBrowse() {
  const [params, setParams] = useSearchParams()
  const get = (k) => params.get(k) ?? ''
  const page = Number(params.get('page')) || 1
  const sort = get('sort') || 'newest'

  const { data, error, loading, reload } = useApi('/listings', {
    fibre: get('fibre') || undefined,
    weightClass: get('weightClass') || undefined,
    grade: get('grade') || undefined,
    q: get('q') || undefined,
    sort,
    page,
    pageSize: 12,
  })

  // the search box is typed into freely and applied on Enter / "Search"
  const [text, setText] = useState(get('q'))
  useEffect(() => setText(get('q')), [params]) // eslint-disable-line react-hooks/exhaustive-deps

  function setParam(key, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page') // a new filter starts again from page 1
    setParams(next)
  }

  const active = FILTER_KEYS.filter((k) => get(k)).length

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Browse fabric</span>
          <h2>Off-cuts on sale now</h2>
          <p className="text-sm text-muted">
            {data ? `${data.total} ${data.total === 1 ? 'lot' : 'lots'} live` : 'Loading…'} · graded, priced, picked up and delivered by Reweave
          </p>
        </div>
      </div>

      <div className="card card--pad-sm filters">
        <form className="filters-search" role="search" onSubmit={(e) => { e.preventDefault(); setParam('q', text.trim()) }}>
          <label className="sr-only" htmlFor="browse-q">Search lots</label>
          <input id="browse-q" className="input" type="search" placeholder="Search: denim, pastel cotton, canvas…"
            value={text} onChange={(e) => setText(e.target.value)} />
          <button type="submit" className="btn">Search</button>
        </form>

        <div className="filters-row">
          <label className="filter">
            <span className="label">Fibre</span>
            <select className="select" value={get('fibre')} onChange={(e) => setParam('fibre', e.target.value)}>
              <option value="">All fibres</option>
              {FIBRES.map((f) => <option key={f}>{f}</option>)}
            </select>
          </label>
          <label className="filter">
            <span className="label">Fabric weight</span>
            <select className="select" value={get('weightClass')} onChange={(e) => setParam('weightClass', e.target.value)}>
              <option value="">Any weight</option>
              {WEIGHT_CLASSES.map((w) => <option key={w}>{w}</option>)}
            </select>
          </label>
          <label className="filter">
            <span className="label">Grade</span>
            <select className="select" value={get('grade')} onChange={(e) => setParam('grade', e.target.value)}>
              <option value="">Any grade</option>
              {GRADES.map((g) => <option key={g} value={g}>{g} · {GRADE_HINT[g]}</option>)}
            </select>
          </label>
          <label className="filter">
            <span className="label">Sort</span>
            <select className="select" value={sort} onChange={(e) => setParam('sort', e.target.value === 'newest' ? '' : e.target.value)}>
              {SORTS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
            </select>
          </label>
        </div>

        {active > 0 && (
          <div className="row wrap mt-3">
            <span className="text-xs text-muted">{active} {active === 1 ? 'filter' : 'filters'} on</span>
            <button type="button" className="btn btn--link text-xs" onClick={() => setParams(sort !== 'newest' ? { sort } : {})}>
              Clear filters
            </button>
          </div>
        )}
      </div>

      <div className="mt-5">
        {loading && !data ? (
          <StateView status="loading" rows={4} label="Finding lots…" />
        ) : error ? (
          <StateView status="error" message={error} onAction={reload} />
        ) : data.items.length === 0 ? (
          <StateView status="empty" icon="⌕" title={active ? 'No lots match these filters' : 'Nothing on sale right now'}
            message={active ? 'Try fewer filters, or another word.' : 'New lots are posted every day. Check back soon.'}
            actionLabel={active ? 'Clear filters' : undefined} onAction={active ? () => setParams({}) : undefined} />
        ) : (
          <>
            <div className={'grid-3' + (loading ? ' is-refreshing' : '')}>
              {data.items.map((lot) => (
                <ListingCard key={lot.id} listing={lot} showFactory to={`/buyer/listings/${lot.id}`}
                  action={<SaveButton listing={lot} />} />
              ))}
            </div>
            <Pager page={data.page} pages={data.pages} onPage={(p) => setParam('page', String(p))} />
          </>
        )}
      </div>
    </>
  )
}
