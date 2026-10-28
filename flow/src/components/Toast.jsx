import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'

/* ==========================================================================
   Toast.jsx  —  SHORT "THAT WORKED / THAT FAILED" MESSAGES
   --------------------------------------------------------------------------
     const toast = useToast()
     toast.success('Lot published')        // green edge, 4 s
     toast.error(apiError(err))            // red edge, 6 s, announced as an alert
     toast.show('Logged out')              // neutral

   <ToastProvider> wraps the whole app in main.jsx, so any page can call it.
   ========================================================================== */

const ToastContext = createContext(null)

export function useToast() {
  return useContext(ToastContext)
}

let nextId = 0
const MAX_VISIBLE = 4

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])
  const timers = useRef(new Map())

  const dismiss = useCallback((id) => {
    setToasts((list) => list.filter((t) => t.id !== id))
    clearTimeout(timers.current.get(id))
    timers.current.delete(id)
  }, [])

  const show = useCallback(
    (message, { tone = '', duration = 4000 } = {}) => {
      const id = ++nextId
      setToasts((list) => [...list.slice(-(MAX_VISIBLE - 1)), { id, message, tone }])
      timers.current.set(id, setTimeout(() => dismiss(id), duration))
      return id
    },
    [dismiss]
  )

  // clear pending timers if the provider ever unmounts
  useEffect(() => {
    const pending = timers.current
    return () => pending.forEach(clearTimeout)
  }, [])

  const value = useMemo(
    () => ({
      show,
      dismiss,
      success: (message, opts) => show(message, { ...opts, tone: 'ok' }),
      warn: (message, opts) => show(message, { ...opts, tone: 'warn' }),
      error: (message, opts) => show(message, { duration: 6000, ...opts, tone: 'bad' }),
    }),
    [show, dismiss]
  )

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toasts" aria-label="Messages">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={'toast' + (t.tone ? ` toast--${t.tone}` : '')}
            role={t.tone === 'bad' ? 'alert' : 'status'}
          >
            <span className="grow">{t.message}</span>
            <button type="button" className="toast-close" onClick={() => dismiss(t.id)} aria-label="Dismiss message">
              ×
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
