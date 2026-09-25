import { createContext, useContext, useState, useEffect } from 'react'
import { DEMO_ACCOUNTS } from '../data/users.js'

// 1. create the box
const AuthContext = createContext(null)

// 2. a tiny helper so pages can write:  const { user } = useAuth()
export function useAuth() {
  return useContext(AuthContext)
}

// 3. the provider — main.jsx wraps the whole app in this
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true) // true while we read localStorage

  // When the app first opens, restore the previous session (if any)
  useEffect(() => {
    const saved = localStorage.getItem('reweave_user')
    if (saved) setUser(JSON.parse(saved))
    setLoading(false)
  }, [])

  // keep localStorage in sync whenever `user` changes
  function persist(nextUser) {
    setUser(nextUser)
    if (nextUser) localStorage.setItem('reweave_user', JSON.stringify(nextUser))
    else localStorage.removeItem('reweave_user')
  }

  /* ---------- LOGIN ----------
     Returns { ok: true, user } or { ok: false, message }
     -> later: const res = await axios.post('/api/auth/login', {email, password}) */
  function login(email, password) {
    const found = DEMO_ACCOUNTS.find(
      (a) => a.email.toLowerCase() === email.trim().toLowerCase()
    )
    if (!found) return { ok: false, message: 'No account found with this email.' }
    if (found.password !== password) return { ok: false, message: 'Wrong password.' }

    const { password: _hide, ...safeUser } = found // never keep the password around
    persist(safeUser)
    return { ok: true, user: safeUser }
  }

  /* ---------- SIGNUP ----------
     form = { name, email, password, role, city, phone, businessType } */
  function signup(form) {
    const exists = DEMO_ACCOUNTS.some(
      (a) => a.email.toLowerCase() === form.email.trim().toLowerCase()
    )
    if (exists) return { ok: false, message: 'That email is already registered.' }

    const newUser = {
      id: 'u' + Date.now(),
      name: form.name,
      email: form.email,
      role: form.role,              // 'factory' or 'buyer'
      city: form.city,
      phone: form.phone,
      businessType: form.businessType,
      // seed values so a brand-new account still renders a sensible dashboard
      joinedOn: new Date().toISOString().slice(0, 10),
      verified: false,
    }
    persist(newUser)
    return { ok: true, user: newUser }
  }

  function logout() {
    persist(null)
  }

  // helper used by ProtectedRoute + Sidebar
  const homePath = user?.role === 'buyer' ? '/buyer' : '/seller'

  const value = { user, loading, login, signup, logout, homePath }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
