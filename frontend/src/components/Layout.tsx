import { NavLink, Outlet } from 'react-router-dom'

const links = [
  { to: '/', label: 'Review', end: true },
  { to: '/jobs', label: 'Jobs' },
  { to: '/applications', label: 'Applications' },
  { to: '/profile', label: 'Profile' },
  { to: '/check-ins', label: 'Check-ins' },
]

export default function Layout() {
  return (
    <div className="desk">
      <aside className="rail">
        <div>
          <NavLink to="/" className="brand">
            Job Overnight
          </NavLink>
          <p className="rail-note">Filled overnight. You approve the send.</p>
        </div>
        <nav>
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end}>
              {link.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="desk-main">
        <Outlet />
      </div>
    </div>
  )
}
