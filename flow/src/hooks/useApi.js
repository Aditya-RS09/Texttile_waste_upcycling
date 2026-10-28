import { useCallback, useEffect, useRef, useState } from 'react'
import api, { apiError } from '../api/client.js'

/* ==========================================================================
   useApi.js  —  "LOAD SOMETHING, SHOW LOADING / ERROR, LET ME RELOAD"
   --------------------------------------------------------------------------
     const { data, error, loading, reload, setData } = useApi('/listings/mine', { status })
     if (loading) return <StateView status="loading" />
     if (error)   return <StateView status="error" message={error} onAction={reload} />

   - `params` are sent as the query string; the request re-runs when they change
   - pass `null` as the path to skip loading (e.g. until an id is known)
   - an answer that arrives after a newer request started is ignored, so
     clicking filters quickly never shows stale results
   ========================================================================== */
export default function useApi(path, params) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(Boolean(path))
  const latest = useRef(0)
  const key = JSON.stringify(params ?? {}) // re-run only when the values change, not the object

  const load = useCallback(async () => {
    if (!path) return
    const ticket = ++latest.current
    setLoading(true)
    setError('')
    try {
      const res = await api.get(path, { params: JSON.parse(key) })
      if (ticket === latest.current) setData(res.data)
    } catch (err) {
      if (ticket === latest.current) setError(apiError(err))
    } finally {
      if (ticket === latest.current) setLoading(false)
    }
  }, [path, key])

  useEffect(() => {
    load()
  }, [load])

  return { data, error, loading, reload: load, setData }
}
