import { NavLink, Outlet } from 'react-router-dom'

export default function Layout() {
  return (
    <div className="shell">
      <header className="topbar">
        <NavLink to="/" className="brand">
          Job Overnight
        </NavLink>
        <nav className="nav">
          <NavLink to="/profile" className={({ isActive }) => (isActive ? 'active' : undefined)}>
            Profile
          </NavLink>
          <NavLink to="/jobs" className={({ isActive }) => (isActive ? 'active' : undefined)}>
            Jobs
          </NavLink>
          <NavLink
            to="/applications"
            className={({ isActive }) => (isActive ? 'active' : undefined)}
          >
            Applications
          </NavLink>
        </nav>
      </header>
      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}
