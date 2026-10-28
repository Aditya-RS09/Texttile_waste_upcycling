import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from './Toast.jsx'
import GlassButton from './GlassButton.jsx'

/* ---------- One menu per role. `to: null` = screen arrives in a later phase
   (docs/implementation-plan.md); it shows greyed out on desktop and is hidden
   in the phone tab bar. ---------- */
const NAV = {
  seller: [
    { group: 'Main', items: [
      { icon: '▦', label: 'Dashboard',    to: '/seller' },
      { icon: '＋', label: 'Post scrap',   to: '/seller/post' },
      { icon: '▤', label: 'My listings',  to: '/seller/listings' },
    ]},
    { group: 'Business', items: [
      { icon: '↻', label: 'Orders',       to: '/seller/orders' },
      { icon: '₹', label: 'Earnings',     to: '/seller/earnings' },
      { icon: '◈', label: 'Impact',       to: '/seller/impact' },
    ]},
  ],
  buyer: [
    { group: 'Main', items: [
      { icon: '▦', label: 'Dashboard',    to: '/buyer' },
      { icon: '⌕', label: 'Browse fabric',to: '/buyer/browse' },
      { icon: '♡', label: 'Saved lots',   to: '/buyer/saved' },
    ]},
    { group: 'Business', items: [
      { icon: '↻', label: 'My orders',    to: '/buyer/orders' },
      { icon: '₹', label: 'Payments',     to: '/buyer/payments' },
      { icon: '◈', label: 'Impact',       to: '/buyer/impact' },
    ]},
  ],
  admin: [
    { group: 'Admin', items: [
      { icon: '▦', label: 'Overview',     to: '/admin' },
    ]},
  ],
}

const ROLE_LABEL = { seller: 'Garment unit', buyer: 'Buyer', admin: 'Admin' }
const SEARCH_HINT = {
  seller: 'Search your listings, orders…',
  buyer: 'Search cotton, denim, canvas…',
  admin: 'Search units, orders…',
}

export default function DashboardLayout() {
  const { user, logout } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const menu = NAV[user.role] ?? []

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
    toast.show("You're logged out.")
  }

  // "AT Garments" -> "AG"  (for the round avatar)
  const initials = (user.name || '?')
    .split(/\s+/)
    .filter(Boolean)
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()

  return (
    <div className="dash">
      {/* ================= SIDEBAR (a bottom tab bar on phones) ================= */}
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-name">REWEAVE</span>
        </div>

        {menu.map((section) => (
          <div className="sidebar-group" key={section.group}>
            <span className="micro">{section.group}</span>
            <nav className="sidebar-nav" aria-label={section.group}>
              {section.items.map((item) =>
                item.to ? (
                  /* NavLink automatically gets class "active" on the current URL */
                  <NavLink
                    key={item.label}
                    to={item.to}
                    // the role's home ("/seller") is only active on itself; other items
                    // stay active on their sub-pages ("/seller/listings/5/edit")
                    end={item.to.split('/').length === 2}
                    className={({ isActive }) => 'sidebar-link' + (isActive ? ' active' : '')}
                  >
                    <span className="sidebar-icon" aria-hidden="true">{item.icon}</span>
                    <span className="label-text">{item.label}</span>
                  </NavLink>
                ) : (
                  /* not built yet — shown on desktop, clearly marked, not focusable */
                  <span
                    key={item.label}
                    className="sidebar-link sidebar-link--soon"
                    aria-disabled="true"
                    title="Coming in a later update"
                  >
                    <span className="sidebar-icon" aria-hidden="true">{item.icon}</span>
                    <span className="label-text grow">{item.label}</span>
                    <span className="label-text sidebar-soon">soon</span>
                  </span>
                )
              )}
            </nav>
          </div>
        ))}

        {/* the little account block pinned to the bottom */}
        <div className="sidebar-user">
          <div className="row">
            <div className="avatar avatar--sm" aria-hidden="true">{initials}</div>
            <div className="grow user-text" style={{ minWidth: 0 }}>
              <div className="text-sm" style={{ color: '#fff', fontWeight: 600 }}>
                {user.name}
              </div>
              <div className="text-xs" style={{ color: '#6B6058' }}>
                {ROLE_LABEL[user.role] ?? user.role}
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
            <span className="text-muted" aria-hidden="true">⌕</span>
            <input aria-label="Search" placeholder={SEARCH_HINT[user.role]} />
          </div>

          <div className="row">
            {/* the notification list arrives with the notifications API (Phase 10) */}
            <GlassButton variant="light" size="sm" aria-label="Notifications" title="Notifications coming soon" disabled>
              🔔
            </GlassButton>
            <GlassButton variant="light" size="sm" onClick={handleLogout}>
              Log out
            </GlassButton>
            <div className="avatar" title={user.name} aria-hidden="true">{initials}</div>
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
