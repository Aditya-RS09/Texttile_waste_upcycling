import Modal from './Modal.jsx'
import GlassButton from './GlassButton.jsx'

/* "Are you sure?" before anything that can't be undone easily
   (withdraw a lot, cancel an order, refund, withdraw money).

     <ConfirmDialog open={Boolean(target)} title="Withdraw L-1041?"
       message="Buyers won't see it any more." confirmLabel="Withdraw"
       busy={busy} onConfirm={doIt} onCancel={() => setTarget(null)} />  */
export default function ConfirmDialog({
  open, title, message, confirmLabel = 'Confirm', cancelLabel = 'Keep it',
  danger = false, busy = false, onConfirm, onCancel, children,
}) {
  return (
    <Modal open={open} onClose={onCancel} title={title} dismissable={!busy}>
      {message && <p className="text-sm text-muted">{message}</p>}
      {children}
      <div className="modal-actions">
        <GlassButton variant="light" size="sm" onClick={onCancel} disabled={busy} autoFocus>
          {cancelLabel}
        </GlassButton>
        <GlassButton variant={danger ? 'dark' : 'primary'} size="sm" onClick={onConfirm} disabled={busy}>
          {busy ? 'Working…' : confirmLabel}
        </GlassButton>
      </div>
    </Modal>
  )
}
