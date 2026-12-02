import { useNavigate, useSearchParams } from 'react-router-dom'

import useApi from '../hooks/useApi.js'
import ListingCard from '../components/ListingCard.jsx'
import SaveButton from '../components/SaveButton.jsx'
import StateView from '../components/StateView.jsx'
import Pager from '../components/Pager.jsx'

/* SAVED LOTS (/buyer/saved): GET /saved, newest save first, any status, so a
   saved lot that sold still shows (marked Sold). Un-saving removes the card. */
export default function BuyerSaved() {
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const { data, error, loading, reload, setData } = useApi('/saved', { page, pageSize: 12 })

  function removed(id) {
    setData((d) => ({ ...d, items: d.items.filter((l) => l.id !== id), total: d.total - 1 }))
  }

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Saved lots</span>
          <h2>Lots you're watching</h2>
          <p className="text-sm text-muted">
            {data ? `${data.total} saved · ${data.items.filter((l) => l.status === 'live').length} on this page still for sale` : 'Loading…'}
          </p>
        </div>
      </div>

      {loading && !data ? (
        <StateView status="loading" rows={4} />
      ) : error ? (
        <StateView status="error" message={error} onAction={reload} />
      ) : data.items.length === 0 ? (
        <StateView status="empty" icon="♡" title="No saved lots yet"
          message="Tap ♡ on any lot to keep it here while you decide." actionLabel="Browse fabric" onAction={() => navigate('/buyer/browse')} />
      ) : (
        <>
          <div className="grid-3">
            {data.items.map((lot) => (
              <ListingCard key={lot.id} listing={lot} showFactory to={`/buyer/listings/${lot.id}`}
                action={<SaveButton listing={lot} onChange={({ saved }) => !saved && removed(lot.id)} />} />
            ))}
          </div>
          <Pager page={data.page} pages={data.pages} onPage={(p) => setParams({ page: String(p) })} />
        </>
      )}
    </>
  )
}
