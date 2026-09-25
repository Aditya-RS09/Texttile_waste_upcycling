import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'

export default function ProtectedRoute({ allow, children }) {
  const { user, loading, homePath } = useAuth()

  // 1. we have not finished checking localStorage yet
  if (loading) return null

  // 2. nobody is logged in
  if (!user) return <Navigate to="/login" replace />

  // 3. logged in, but this page belongs to the other role
  if (allow && user.role !== allow) return <Navigate to={homePath} replace />

  // all good — show the page
  return children
}
