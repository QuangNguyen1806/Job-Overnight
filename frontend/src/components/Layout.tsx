import { NavLink, Outlet } from 'react-router-dom'

const links = [
  { to: '/', label: 'Review', end: true },
  { to: '/profile', label: 'Resume' },
  { to: '/jobs', label: 'Compare' },
  { to: '/applications', label: 'Applications' },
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
          <p className="rail-note">You submit on the company site. Then confirm it here.</p>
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
