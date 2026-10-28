import { useCallback, useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'

import api, { apiError } from '../api/client.js'
import { timeAgo } from '../lib/format.js'

/* ==========================================================================
   NotificationBell.jsx  —  THE 🔔 IN THE TOP BAR
   --------------------------------------------------------------------------
     GET  /notifications?limit=12      -> { items, unread }
     POST /notifications/read {ids?}   -> marks those (or everything) read
   Refreshes when the page changes and once a minute, so a new order or a
   delivery shows up without a reload. Opening the list doesn't mark it read:
   clicking an item does, or "Mark all read".
   ========================================================================== */
const POLL_MS = 60_000

export default function NotificationBell() {
  const { pathname } = useLocation()
  const [data, setData] = useState({ items: [], unread: 0 })
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const wrap = useRef(null)
  const button = useRef(null)

  const load = useCallback(async () => {
    try {
      const res = await api.get('/notifications', { params: { limit: 12 } })
      setData(res.data)
      setError('')
    } catch (err) {
      setError(apiError(err))
    }
  }, [])

  // on every page change, and every minute while the tab is open
  useEffect(() => {
    load()
  }, [load, pathname])
  useEffect(() => {
    const timer = setInterval(() => document.visibilityState === 'visible' && load(), POLL_MS)
    return () => clearInterval(timer)
  }, [load])

  // close on a click outside or on Esc (focus goes back to the bell)
  useEffect(() => {
    if (!open) return
    const onClick = (e) => !wrap.current?.contains(e.target) && setOpen(false)
    const onKey = (e) => {
      if (e.key === 'Escape') {
        setOpen(false)
        button.current?.focus()
      }
    }
    document.addEventListener('mousedown', onClick)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onClick)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  async function markRead(ids) {
    // update the screen at once; the server's count wins when it answers
    setData((d) => ({
      items: d.items.map((n) => (!ids || ids.includes(n.id) ? { ...n, isRead: true } : n)),
      unread: ids ? Math.max(0, d.unread - ids.filter((id) => d.items.find((n) => n.id === id && !n.isRead)).length) : 0,
    }))
    try {
      const res = await api.post('/notifications/read', ids ? { ids } : {})
      setData((d) => ({ ...d, unread: res.data.unread }))
    } catch {
      load()
    }
  }

  const count = data.unread > 9 ? '9+' : data.unread

  return (
    <div className="bell" ref={wrap}>
      <button
        ref={button}
        type="button"
        className="glass gbtn gbtn--light gbtn--sm bell-btn"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-controls="bell-panel"
        aria-label={data.unread ? `Notifications, ${data.unread} unread` : 'Notifications'}
      >
        🔔
      </button>
      {/* outside the button: the glass button clips anything that sticks out */}
      {data.unread > 0 && <span className="bell-count" aria-hidden="true">{count}</span>}

      {open && (
        <div className="bell-panel" id="bell-panel" role="region" aria-label="Notifications">
          <div className="bell-head">
            <strong>Notifications</strong>
            {data.unread > 0 && (
              <button type="button" className="btn btn--link text-xs" onClick={() => markRead(null)}>Mark all read</button>
            )}
          </div>
          {error ? (
            <p className="text-sm text-muted bell-empty">{error}</p>
          ) : data.items.length === 0 ? (
            <p className="text-sm text-muted bell-empty">Nothing yet. New orders, payments and deliveries show up here.</p>
          ) : (
            <ul className="bell-list">
              {data.items.map((n) => (
                <li key={n.id}>
                  <button type="button" className={'bell-item' + (n.isRead ? '' : ' bell-item--unread')}
                    onClick={() => !n.isRead && markRead([n.id])}>
                    <span className="bell-icon" aria-hidden="true">{n.icon}</span>
                    <span className="grow">
                      <span className="bell-text">{n.text}</span>
                      <span className="text-xs text-muted">{n.meta && <>{n.meta} · </>}{timeAgo(n.createdAt)}</span>
                    </span>
                    {!n.isRead && <span className="bell-dot" aria-label="unread" />}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}
