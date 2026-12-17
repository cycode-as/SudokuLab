import { NavLink } from 'react-router-dom'

const links = [
  { to: '/',         label: 'Dashboard' },
  { to: '/play',     label: 'Play' },
  { to: '/solver',   label: 'Solver' },
  { to: '/analysis', label: 'Analysis' },
  { to: '/reports',  label: 'Reports' },
]

export default function NavBar() {
  return (
    <nav className="bg-white shadow-card">
      <div className="max-w-5xl mx-auto px-4 h-16 flex items-center justify-between">
        {/* Brand */}
        <div className="flex items-center gap-2">
          <span className="w-8 h-8 rounded-xl bg-amber flex items-center justify-center text-lg">
            🔢
          </span>
          <span className="font-extrabold text-lg text-ink tracking-tight">SudokuLab</span>
        </div>

        {/* Links */}
        <div className="flex items-center gap-1">
          {links.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                isActive
                  ? 'px-4 py-2 rounded-2xl bg-amber text-ink text-sm font-bold transition-all'
                  : 'px-4 py-2 rounded-2xl text-muted text-sm font-medium hover:bg-gray-100 hover:text-ink transition-all'
              }
            >
              {label}
            </NavLink>
          ))}
        </div>
      </div>
    </nav>
  )
}
