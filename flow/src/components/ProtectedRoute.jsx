import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import StateView from './StateView.jsx'

/* Guards a role's area. The role here only decides which screens to show;
   the API still checks the real role on every request. */
export default function ProtectedRoute({ allow, children }) {
  const { user, loading, homePath } = useAuth()

  // 1. a token exists but we haven't confirmed who it belongs to yet
  if (loading) return <StateView status="loading" label="Checking your session…" full />

  // 2. nobody is logged in
  if (!user) return <Navigate to="/login" replace />

  // 3. logged in, but this area belongs to another role
  if (allow && user.role !== allow) return <Navigate to={homePath} replace />

  // all good — show the page
  return children
}
