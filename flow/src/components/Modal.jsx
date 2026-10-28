import { useEffect, useId, useRef } from 'react'

/* ==========================================================================
   Modal.jsx  —  A POP-UP PANEL (built on the browser's own <dialog>)
   --------------------------------------------------------------------------
     <Modal open={isOpen} onClose={() => setOpen(false)} title="Withdraw lot?">
       ...content and buttons...
     </Modal>

   showModal() gives us, for free: focus moves into the panel, Tab stays
   inside it, Esc closes it, and the page behind can't be clicked.
   `dismissable={false}` keeps it open while something is in progress.
   ========================================================================== */
export default function Modal({ open, onClose, title, children, dismissable = true, wide = false }) {
  const ref = useRef(null)
  const titleId = useId()

  // keep the real <dialog> in step with the `open` prop
  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  return (
    <dialog
      ref={ref}
      className={'modal' + (wide ? ' modal--wide' : '')}
      aria-labelledby={title ? titleId : undefined}
      // Esc: the browser fires "cancel"; we decide whether that's allowed
      onCancel={(e) => {
        e.preventDefault()
        if (dismissable) onClose?.()
      }}
      // a click on the dimmed backdrop lands on the <dialog> element itself
      onClick={(e) => {
        if (e.target === ref.current && dismissable) onClose?.()
      }}
    >
      {open && (
        <div className="modal-body">
          {title && <h3 id={titleId} className="modal-title">{title}</h3>}
          {children}
        </div>
      )}
    </dialog>
  )
}
