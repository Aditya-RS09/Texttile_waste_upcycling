/* ==========================================================================
   DashboardLayout.jsx  —  THE FRAME AROUND BOTH DASHBOARDS
   --------------------------------------------------------------------------
   Both the seller and the buyer see the same 3-part frame:

        +----------+--------------------------------+
        | SIDEBAR  |  TOPBAR (frosted glass)        |
        |  (dark)  |--------------------------------|
        |          |  <Outlet /> = the actual page  |
        +----------+--------------------------------+

   <Outlet /> is a react-router placeholder. App.jsx decides what goes in it:
     /seller -> SellerDashboard.jsx
     /buyer  -> BuyerDashboard.jsx

   The menu changes with the role — see NAV below.
   ========================================================================== */

import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import GlassButton from './GlassButton.jsx'

/* ---------- The two menus. `to: null` = screen not built in this build. ---- */
const NAV = {
  seller: [
    { group: 'Main', items: [
      { icon: '▦', label: 'Dashboard',    to: '/seller' },
      { icon: '＋', label: 'Post scrap',   to: null },
      { icon: '▤', label: 'My listings',  to: null },
    ]},
    { group: 'Business', items: [
      { icon: '↻', label: 'Orders',       to: null },
      { icon: '₹', label: 'Earnings',     to: null },
      { icon: '◈', label: 'Impact',       to: null },
    ]},
  ],
  buyer: [
    { group: 'Main', items: [
      { icon: '▦', label: 'Dashboard',    to: '/buyer' },
      { icon: '⌕', label: 'Browse fabric',to: null },
      { icon: '♡', label: 'Saved lots',   to: null },
    ]},
    { group: 'Business', items: [
      { icon: '↻', label: 'My orders',    to: null },
      { icon: '₹', label: 'Payments',     to: null },
      { icon: '◈', label: 'Impact',       to: null },
    ]},
  ],
}

export default function DashboardLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const menu = NAV[user.role] ?? NAV.seller

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  // "Gupta Garments" -> "GG"  (for the round avatar)
  const initials = user.name
    .split(' ')
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()

  return (
    <div className="dash">
      {/* ================= SIDEBAR ================= */}
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-name">REWEAVE</span>
        </div>

        {menu.map((section) => (
          <div className="sidebar-group" key={section.group}>
            <span className="micro">{section.group}</span>
            <nav className="sidebar-nav">
              {section.items.map((item) =>
                item.to ? (
                  /* NavLink automatically gets class "active" on the current URL */
                  <NavLink
                    key={item.label}
                    to={item.to}
                    end
                    className={({ isActive }) =>
                      'sidebar-link' + (isActive ? ' active' : '')
                    }
                  >
                    <span className="sidebar-icon">{item.icon}</span>
                    <span className="label-text">{item.label}</span>
                  </NavLink>
                ) : (
                  /* not built yet — shown, but clearly marked */
                  <span
                    key={item.label}
                    className="sidebar-link"
                    style={{ opacity: 0.45, cursor: 'default' }}
                    title="Screen not part of this build"
                  >
                    <span className="sidebar-icon">{item.icon}</span>
                    <span className="label-text grow">{item.label}</span>
                    <span className="label-text text-xs">soon</span>
                  </span>
                )
              )}
            </nav>
          </div>
        ))}

        {/* the little account block pinned to the bottom */}
        <div className="sidebar-user">
          <div className="row">
            <div className="avatar avatar--sm">{initials}</div>
            <div className="grow user-text" style={{ minWidth: 0 }}>
              <div className="text-sm" style={{ color: '#fff', fontWeight: 600 }}>
                {user.name}
              </div>
              <div className="text-xs" style={{ color: '#6B6058' }}>
                {user.role === 'seller' ? 'Garment unit' : 'Buyer'}
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* ================= MAIN COLUMN ================= */}
      <div className="dash-main">
        {/* --- frosted-glass topbar --- */}
        <header className="topbar">
          <div className="searchbar">
            <span className="text-muted">⌕</span>
            <input
              placeholder={
                user.role === 'seller'
                  ? 'Search your listings, orders…'
                  : 'Search cotton, denim, canvas…'
              }
            />
          </div>

          <div className="row">
            <GlassButton variant="light" size="sm">
              🔔 <span>3</span>
            </GlassButton>
            <GlassButton variant="light" size="sm" onClick={handleLogout}>
              Log out
            </GlassButton>
            <div className="avatar">{initials}</div>
          </div>
        </header>

        {/* --- the page itself --- */}
        <main className="dash-content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
