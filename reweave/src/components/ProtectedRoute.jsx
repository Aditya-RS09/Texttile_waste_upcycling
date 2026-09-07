/* ==========================================================================
   ProtectedRoute.jsx  —  THE DOOR GUARD
   --------------------------------------------------------------------------
   Wrap any route in this and three checks happen before the page renders:

     1. still reading localStorage?  -> show nothing for a moment
     2. not logged in?               -> send to /login
     3. logged in as the wrong role? -> send to YOUR OWN dashboard
        (a buyer can never open /seller and vice-versa)

   Usage in App.jsx:
     <ProtectedRoute allow="seller"><DashboardLayout /></ProtectedRoute>
   ========================================================================== */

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
