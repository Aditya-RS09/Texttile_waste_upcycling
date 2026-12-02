/* ==========================================================================
   App.jsx  —  THE ROUTE MAP  (which URL shows which page)
   --------------------------------------------------------------------------
     /login, /signup    public (a logged-in user is sent to their dashboard)
     /forgot-password   public help page (no e-mail service in this version)
     /seller            SELLER dashboard  (garment unit that UPLOADS scrap)
       /seller/post                 post scrap (photo -> AI draft -> publish)
       /seller/listings             my listings (?status=&q=&page=)
       /seller/listings/:id/edit    edit one lot
       /seller/orders[/:id]         orders received + detail (Mark picked up)
       /seller/earnings             payouts, simulated withdraw, CSV report
       /seller/impact               impact records (kg, CO₂, ₹)
       /seller/settings             profile, GST, pickup address
     /buyer             BUYER  dashboard  (bag/toy makers who BUY it)
       /buyer/browse                browse live lots (?fibre=&weightClass=&grade=&q=&sort=&page=)
       /buyer/listings/:id          one lot: save, buy (checkout)
       /buyer/saved                 saved lots
       /buyer/orders[/:id]          my orders + detail (Pay now / Cancel)
       /buyer/payments              payment history
       /buyer/impact                impact records
       /buyer/settings              profile + match preferences (#interests)
     /admin             ADMIN  overview   (verifies units, runs deliveries)
       /admin/units                 verify garment units (?verified=&q=)
       /admin/orders[/:id]          every order; in transit / delivered / refund
     anything else      your own dashboard, or /login if logged out

   <ProtectedRoute allow="..."> is the guard:
     not logged in      -> /login
     wrong role         -> your own dashboard
   The full route list for later phases is in docs/app-flow.md.
   ========================================================================== */

import { Routes, Route, Navigate } from 'react-router-dom'

import { useAuth } from './context/AuthContext.jsx'
import ProtectedRoute from './components/ProtectedRoute.jsx'
import DashboardLayout from './components/DashboardLayout.jsx'

import Login from './pages/Login.jsx'
import Signup from './pages/Signup.jsx'
import SellerDashboard from './pages/SellerDashboard.jsx'
import BuyerDashboard from './pages/BuyerDashboard.jsx'
import AdminHome from './pages/AdminHome.jsx'
import SellerPost from './pages/SellerPost.jsx'
import SellerListings from './pages/SellerListings.jsx'
import SellerListingEdit from './pages/SellerListingEdit.jsx'
import BuyerBrowse from './pages/BuyerBrowse.jsx'
import ListingDetail from './pages/ListingDetail.jsx'
import BuyerSaved from './pages/BuyerSaved.jsx'
import OrdersPage from './pages/OrdersPage.jsx'
import OrderDetail from './pages/OrderDetail.jsx'
import SellerEarnings from './pages/SellerEarnings.jsx'
import BuyerPayments from './pages/BuyerPayments.jsx'
import ImpactPage from './pages/ImpactPage.jsx'
import Settings from './pages/Settings.jsx'
import AdminUnits from './pages/AdminUnits.jsx'
import ForgotPassword from './pages/ForgotPassword.jsx'

/* "/" and unknown URLs land on the right place for whoever is (or isn't) logged in */
function HomeRedirect() {
  const { user, loading, homePath } = useAuth()
  if (loading) return null
  return <Navigate to={user ? homePath : '/login'} replace />
}

/* login/signup make no sense when already logged in */
function PublicOnly({ children }) {
  const { user, loading, homePath } = useAuth()
  if (loading) return null
  return user ? <Navigate to={homePath} replace /> : children
}

/* one dashboard shell per role; later phases add child routes inside each */
function RoleArea({ role }) {
  return (
    <ProtectedRoute allow={role}>
      <DashboardLayout />
    </ProtectedRoute>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomeRedirect />} />

      {/* ---------- public ---------- */}
      <Route path="/login" element={<PublicOnly><Login /></PublicOnly>} />
      <Route path="/signup" element={<PublicOnly><Signup /></PublicOnly>} />
      <Route path="/forgot-password" element={<PublicOnly><ForgotPassword /></PublicOnly>} />

      {/* ---------- seller side (uploads fabric photos) ---------- */}
      <Route path="/seller" element={<RoleArea role="seller" />}>
        <Route index element={<SellerDashboard />} />
        <Route path="post" element={<SellerPost />} />
        <Route path="listings" element={<SellerListings />} />
        <Route path="listings/:id/edit" element={<SellerListingEdit />} />
        <Route path="orders" element={<OrdersPage role="seller" />} />
        <Route path="orders/:id" element={<OrderDetail role="seller" />} />
        <Route path="earnings" element={<SellerEarnings />} />
        <Route path="impact" element={<ImpactPage role="seller" />} />
        <Route path="settings" element={<Settings role="seller" />} />
      </Route>

      {/* ---------- buyer side (buys fabric) ---------- */}
      <Route path="/buyer" element={<RoleArea role="buyer" />}>
        <Route index element={<BuyerDashboard />} />
        <Route path="browse" element={<BuyerBrowse />} />
        <Route path="listings/:id" element={<ListingDetail />} />
        <Route path="saved" element={<BuyerSaved />} />
        <Route path="orders" element={<OrdersPage role="buyer" />} />
        <Route path="orders/:id" element={<OrderDetail role="buyer" />} />
        <Route path="payments" element={<BuyerPayments />} />
        <Route path="impact" element={<ImpactPage role="buyer" />} />
        <Route path="settings" element={<Settings role="buyer" />} />
      </Route>

      {/* ---------- admin side (verifies units, drives simulated delivery) ---------- */}
      <Route path="/admin" element={<RoleArea role="admin" />}>
        <Route index element={<AdminHome />} />
        <Route path="units" element={<AdminUnits />} />
        <Route path="orders" element={<OrdersPage role="admin" />} />
        <Route path="orders/:id" element={<OrderDetail role="admin" />} />
      </Route>

      <Route path="*" element={<HomeRedirect />} />
    </Routes>
  )
}
