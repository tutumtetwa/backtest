import { useEffect, useState } from 'react'
import { NavLink, Link, useLocation } from 'react-router-dom'
import { BarChart2, Play, TrendingUp, LayoutDashboard, LogOut, Menu, X, Github } from 'lucide-react'
import { useAuthStore } from '../store/authStore'
import Logo from './Logo'

const NAV = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard', end: true },
  { to: '/backtest', icon: BarChart2, label: 'Backtest' },
  { to: '/replay', icon: Play, label: 'Replay' },
  { to: '/strategies', icon: TrendingUp, label: 'Strategies' },
]

export const GITHUB_URL = 'https://github.com/tutumtetwa/backtest'

function NavItems({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className="flex-1 px-3 py-4 space-y-1" aria-label="Main">
      {NAV.map(({ to, icon: Icon, label, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={onNavigate}
          className={({ isActive }) =>
            `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
              isActive ? 'bg-blue-600/15 text-blue-300' : 'text-gray-400 hover:text-gray-100 hover:bg-gray-800/70'
            }`
          }
        >
          <Icon className="w-4 h-4 flex-shrink-0" aria-hidden />
          {label}
        </NavLink>
      ))}
    </nav>
  )
}

function Footer() {
  const { user, logout } = useAuthStore()
  return (
    <div className="px-3 py-4 border-t border-gray-800 space-y-1">
      <a
        href={GITHUB_URL}
        target="_blank"
        rel="noreferrer"
        className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-gray-100 hover:bg-gray-800/70 transition-colors"
      >
        <Github className="w-4 h-4" aria-hidden /> Source code
      </a>
      <p className="px-3 pt-2 text-xs text-gray-500 truncate">{user?.email}</p>
      <button
        onClick={logout}
        className="flex items-center gap-3 w-full px-3 py-2 rounded-lg text-sm font-medium text-gray-400 hover:text-red-300 hover:bg-red-500/10 transition-colors"
      >
        <LogOut className="w-4 h-4" aria-hidden /> Sign out
      </button>
    </div>
  )
}

export default function Layout({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false)
  const location = useLocation()
  useEffect(() => setOpen(false), [location.pathname])
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false)
    addEventListener('keydown', onKey)
    return () => removeEventListener('keydown', onKey)
  }, [])

  return (
    <div className="flex h-[100dvh] bg-gray-950 overflow-hidden">
      {/* Desktop sidebar */}
      <aside className="hidden md:flex w-56 flex-shrink-0 bg-gray-900/60 border-r border-gray-800 flex-col">
        <Link to="/" className="px-5 py-5 border-b border-gray-800">
          <Logo />
        </Link>
        <NavItems />
        <Footer />
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        {/* Mobile top bar */}
        <header className="md:hidden flex items-center justify-between px-4 h-14 border-b border-gray-800 bg-gray-950/90 backdrop-blur sticky top-0 z-30">
          <Link to="/"><Logo /></Link>
          <button
            onClick={() => setOpen(true)}
            className="p-2 -mr-2 rounded-lg text-gray-300 hover:bg-gray-800"
            aria-label="Open menu"
            aria-expanded={open}
          >
            <Menu className="w-5 h-5" />
          </button>
        </header>

        <main className="flex-1 overflow-y-auto">{children}</main>
      </div>

      {/* Mobile drawer */}
      {open && (
        <div className="md:hidden fixed inset-0 z-40" role="dialog" aria-modal="true" aria-label="Menu">
          <button className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} aria-label="Close menu" />
          <aside className="absolute right-0 top-0 h-full w-72 max-w-[85vw] bg-gray-900 border-l border-gray-800 flex flex-col animate-slide-in">
            <div className="flex items-center justify-between px-5 h-14 border-b border-gray-800">
              <Logo />
              <button onClick={() => setOpen(false)} className="p-2 -mr-2 rounded-lg text-gray-300 hover:bg-gray-800" aria-label="Close menu">
                <X className="w-5 h-5" />
              </button>
            </div>
            <NavItems onNavigate={() => setOpen(false)} />
            <Footer />
          </aside>
        </div>
      )}
    </div>
  )
}
