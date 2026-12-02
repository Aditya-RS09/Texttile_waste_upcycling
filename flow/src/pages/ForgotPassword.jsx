import { Link } from 'react-router-dom'

/* /forgot-password: an honest help page. This version has no e-mail or SMS
   service (out of scope, docs/PRD.md), so a self-service reset link can't be
   sent, and a "reset without proof" form would let anyone take over an
   account. The Reweave admin resets passwords after checking who you are. */
export default function ForgotPassword() {
  return (
    <div className="mesh auth auth--single">
      <div className="mesh-blob" />
      <section className="auth-form">
        <div className="glass-card">
          <h2>Forgot your password?</h2>
          <p className="text-sm mt-3" style={{ color: 'rgba(255,255,255,.75)' }}>
            Reweave doesn't send e-mails or texts yet, so we can't mail you a reset link.
          </p>
          <ol className="forgot-steps mt-5">
            <li>Contact the Reweave admin from the phone number or e-mail on your account.</li>
            <li>They check it's you and set a temporary password.</li>
            <li>Log in with it and choose a new one.</li>
          </ol>
          <div className="auth-notice mt-5">
            Trying the demo? Every demo account uses the password <strong>123456</strong>. The accounts are listed on the login page.
          </div>
          <p className="text-sm text-center mt-5">
            <Link to="/login" style={{ color: '#fff', fontWeight: 600, textDecoration: 'underline' }}>← Back to log in</Link>
          </p>
        </div>
      </section>
    </div>
  )
}
