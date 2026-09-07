/* ==========================================================================
   App.jsx  —  THE ROUTE MAP  (which URL shows which page)
   --------------------------------------------------------------------------
   Only 4 screens exist in this build:

     /login             -> Login page
     /signup            -> Sign-up page (you pick Factory or Buyer)
     /seller            -> SELLER dashboard  (garment unit that UPLOADS scrap)
     /buyer             -> BUYER  dashboard  (bag/toy makers who BUY it)

   <ProtectedRoute> is the guard:
     not logged in      -> pushed to /login
     wrong role         -> pushed to your own dashboard
   ========================================================================== */

import { Routes, Route, Navigate } from 'react-router-dom'

import ProtectedRoute from './components/ProtectedRoute.jsx'
import DashboardLayout from './components/DashboardLayout.jsx'

import Login from './pages/Login.jsx'
import Signup from './pages/Signup.jsx'
import SellerDashboard from './pages/SellerDashboard.jsx'
import BuyerDashboard from './pages/BuyerDashboard.jsx'

export default function App() {
  return (
    <Routes>
      {/* opening the site drops you on the login screen */}
      <Route path="/" element={<Navigate to="/login" replace />} />

      {/* ---------- public ---------- */}
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />

      {/* ---------- seller side (uploads fabric photos) ---------- */}
      <Route
        path="/seller"
        element={
          <ProtectedRoute allow="seller">
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<SellerDashboard />} />
      </Route>

      {/* ---------- buyer side (buys fabric) ---------- */}
      <Route
        path="/buyer"
        element={
          <ProtectedRoute allow="buyer">
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<BuyerDashboard />} />
      </Route>

      {/* anything unknown -> login */}
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  )
}
