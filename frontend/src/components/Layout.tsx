
import {
  NavLink,
  Outlet,
  useNavigate,
} from 'react-router-dom'

import { useAuth } from '../state/AuthState'
import '../auth.css'

const links = [
  { to: '/', label: 'Review', end: true },
  { to: '/profile', label: 'Resume' },
  { to: '/jobs', label: 'Compare' },
  { to: '/applications', label: 'Applications' },
  { to: '/check-ins', label: 'Check-ins' },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="desk">
      <aside className="rail">
        <div>
          <NavLink to="/" className="brand">
            Job Overnight
          </NavLink>

          <p className="rail-note">
            You submit on the company site.
            Then confirm it here.
          </p>
        </div>

        <nav>
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end}
            >
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="auth-account">
          <div className="auth-account-name">
            {user?.name}
          </div>

          <div className="auth-account-email">
            {user?.email}
          </div>

          <button
            type="button"
            className="auth-logout"
            onClick={handleLogout}
          >
            Sign out
          </button>
        </div>
      </aside>

      <div className="desk-main">
        <Outlet />
      </div>
    </div>
  )
}
