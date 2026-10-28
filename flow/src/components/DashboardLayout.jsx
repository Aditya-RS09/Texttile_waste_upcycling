import { useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from './Toast.jsx'
import GlassButton from './GlassButton.jsx'
import NotificationBell from './NotificationBell.jsx'

/* ==========================================================================
   DashboardLayout.jsx  —  THE SHELL AROUND EVERY LOGGED-IN PAGE
   --------------------------------------------------------------------------
   sidebar (desktop) / bottom tab bar (phones, under 660 px)
   top bar: search · 🔔 notifications · log out · avatar (-> settings)
   <Outlet/> = the page for the current URL (routes in App.jsx)
   ========================================================================== */

/* One menu per role. `phone: false` keeps an item out of the phone tab bar
   (there it's reached from the avatar instead), so the bar stays thumb-sized;
   `short` is the label the phone tab bar shows when the full one is too long. */
const NAV = {
  seller: [
    { group: 'Main', items: [
      { icon: '▦', label: 'Dashboard',    to: '/seller', short: 'Home' },
      { icon: '＋', label: 'Post scrap',   to: '/seller/post', short: 'Post' },
      { icon: '▤', label: 'My listings',  to: '/seller/listings', short: 'Listings' },
    ]},
    { group: 'Business', items: [
      { icon: '↻', label: 'Orders',       to: '/seller/orders' },
      { icon: '₹', label: 'Earnings',     to: '/seller/earnings' },
      { icon: '◈', label: 'Impact',       to: '/seller/impact' },
    ]},
    { group: 'Account', items: [
      { icon: '⚙', label: 'Settings',     to: '/seller/settings', phone: false },
    ]},
  ],
  buyer: [
    { group: 'Main', items: [
      { icon: '▦', label: 'Dashboard',    to: '/buyer', short: 'Home' },
      { icon: '⌕', label: 'Browse fabric',to: '/buyer/browse', short: 'Browse' },
      { icon: '♡', label: 'Saved lots',   to: '/buyer/saved', short: 'Saved' },
    ]},
    { group: 'Business', items: [
      { icon: '↻', label: 'My orders',    to: '/buyer/orders', short: 'Orders' },
      { icon: '₹', label: 'Payments',     to: '/buyer/payments' },
      { icon: '◈', label: 'Impact',       to: '/buyer/impact' },
    ]},
    { group: 'Account', items: [
      { icon: '⚙', label: 'Settings',     to: '/buyer/settings', phone: false },
    ]},
  ],
  admin: [
    { group: 'Admin', items: [
      { icon: '▦', label: 'Overview',     to: '/admin' },
      { icon: '🏭', label: 'Units',        to: '/admin/units' },
      { icon: '↻', label: 'Orders',       to: '/admin/orders' },
    ]},
  ],
}

const ROLE_LABEL = { seller: 'Garment unit', buyer: 'Buyer', admin: 'Admin' }

/* Top-bar search goes to the page that can search for this role:
   buyer -> Browse, seller -> My listings, admin -> Units. */
const SEARCH = {
  seller: { hint: 'Search your listings…', to: '/seller/listings' },
  buyer: { hint: 'Search cotton, denim, canvas…', to: '/buyer/browse' },
  admin: { hint: 'Search units by name, city, GST…', to: '/admin/units' },
}

export default function DashboardLayout() {
  const { user, logout } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [query, setQuery] = useState('')
  const menu = NAV[user.role] ?? []
  const search = SEARCH[user.role]
  const settingsPath = user.role === 'admin' ? null : `/${user.role}/settings`

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
    toast.show("You're logged out.")
  }

  function handleSearch(e) {
    e.preventDefault()
    const q = query.trim()
    navigate(q ? `${search.to}?q=${encodeURIComponent(q)}` : search.to)
    setQuery('')
  }

  // "AT Garments" -> "AG"  (for the round avatar)
  const initials = (user.name || '?')
    .split(/\s+/)
    .filter(Boolean)
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()

  const avatar = <div className="avatar" aria-hidden="true">{initials}</div>

  return (
    <div className="dash">
      {/* skip straight past the menu with the keyboard */}
      <a href="#main" className="skip-link">Skip to content</a>

      {/* ================= SIDEBAR (a bottom tab bar on phones) ================= */}
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-name">REWEAVE</span>
        </div>

        {menu.map((section) => (
          <div className="sidebar-group" key={section.group}>
            <span className="micro">{section.group}</span>
            <nav className="sidebar-nav" aria-label={section.group}>
              {section.items.map((item) => (
                /* NavLink gets class "active" on the current URL. The role's home
                   ("/seller") is only active on itself; the others stay active on
                   their sub-pages ("/seller/listings/5/edit"). */
                <NavLink
                  key={item.label}
                  to={item.to}
                  end={item.to.split('/').length === 2}
                  aria-label={item.label} // the full name for screen readers, also when the phone shows `short`
                  className={({ isActive }) => 'sidebar-link' + (isActive ? ' active' : '') + (item.phone === false ? ' sidebar-link--desktop' : '')}
                >
                  <span className="sidebar-icon" aria-hidden="true">{item.icon}</span>
                  <span className="label-text">
                    <span className="label-full">{item.label}</span>
                    {item.short && <span className="label-short" aria-hidden="true">{item.short}</span>}
                  </span>
                </NavLink>
              ))}
            </nav>
          </div>
        ))}

        {/* the little account block pinned to the bottom */}
        <div className="sidebar-user">
          <div className="row">
            <div className="avatar avatar--sm" aria-hidden="true">{initials}</div>
            <div className="grow user-text" style={{ minWidth: 0 }}>
              <div className="text-sm" style={{ color: '#fff', fontWeight: 600 }}>{user.name}</div>
              <div className="text-xs" style={{ color: '#6B6058' }}>{ROLE_LABEL[user.role] ?? user.role}</div>
            </div>
          </div>
        </div>
      </aside>

      {/* ================= MAIN COLUMN ================= */}
      <div className="dash-main">
        {/* --- frosted-glass topbar --- */}
        <header className="topbar">
          <form className="searchbar" role="search" onSubmit={handleSearch}>
            <span className="text-muted" aria-hidden="true">⌕</span>
            <input aria-label="Search" placeholder={search.hint} value={query} onChange={(e) => setQuery(e.target.value)} />
          </form>

          <div className="row">
            <NotificationBell />
            <GlassButton variant="light" size="sm" onClick={handleLogout}>Log out</GlassButton>
            {settingsPath ? (
              <Link to={settingsPath} title={`${user.name} · settings`} aria-label="Your profile and settings"
                className={'avatar-link' + (pathname === settingsPath ? ' avatar-link--active' : '')}>
                {avatar}
              </Link>
            ) : (
              <span title={user.name}>{avatar}</span>
            )}
          </div>
        </header>

        {/* --- the page itself --- */}
        <main className="dash-content" id="main" tabIndex={-1}>
          <Outlet />
        </main>
      </div>
    </div>
  )
}
