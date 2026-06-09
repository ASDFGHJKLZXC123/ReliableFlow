import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import {
  Activity,
  Archive,
  Calendar,
  Key,
  Link2,
  List,
  Menu,
  Send,
  X,
} from 'lucide-react'
import { useApiKey } from '../contexts/ApiKeyContext.tsx'
import MockBanner from './MockBanner.tsx'
import ApiKeyModal from './ApiKeyModal.tsx'

const NAV = [
  { to: '/', label: 'Queue Overview', Icon: Activity, end: true },
  { to: '/jobs', label: 'Jobs', Icon: List, end: false },
  { to: '/webhook-endpoints', label: 'Endpoints', Icon: Link2, end: false },
  { to: '/deliveries', label: 'Deliveries', Icon: Send, end: false },
  { to: '/dead-letter', label: 'Dead Letter', Icon: Archive, end: false },
  { to: '/schedules', label: 'Schedules', Icon: Calendar, end: false },
]

function NavItems({ onItemClick }: { onItemClick?: () => void }) {
  return (
    <nav className="flex-1 py-3 space-y-0.5 px-2">
      {NAV.map(({ to, label, Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={onItemClick}
          className={({ isActive }) =>
            `flex items-center gap-3 px-3 py-2 rounded text-sm transition-colors ${
              isActive
                ? 'bg-gray-800 text-white'
                : 'text-gray-400 hover:text-gray-100 hover:bg-gray-800/50'
            }`
          }
        >
          <Icon size={15} />
          {label}
        </NavLink>
      ))}
    </nav>
  )
}

interface SidebarProps {
  onKeyClick: () => void
  onNavClick?: () => void
}

function Sidebar({ onKeyClick, onNavClick }: SidebarProps) {
  const { apiKey } = useApiKey()

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center gap-2 h-14 px-4 border-b border-gray-800 shrink-0">
        <Activity size={17} className="text-emerald-400" />
        <span className="text-white text-sm font-semibold tracking-wide">ReliableFlow</span>
        <span className="ml-1 text-xs text-gray-500 font-normal">admin</span>
        <span
          className={`ml-auto text-[10px] px-2 py-0.5 rounded-full ${
            apiKey ? 'bg-emerald-500/20 text-emerald-200' : 'bg-amber-500/20 text-amber-200'
          }`}
        >
          {apiKey ? 'live data' : 'mock data'}
        </span>
      </div>

      <NavItems onItemClick={onNavClick} />

      <div className="px-3 pb-4 shrink-0">
        <button
          onClick={onKeyClick}
          className="flex items-center gap-2 w-full px-3 py-2 text-xs text-gray-500 hover:text-gray-200 hover:bg-gray-800 rounded transition-colors"
        >
          <Key size={13} />
          <span className="truncate">
            {apiKey ? `${apiKey.slice(0, 14)}…` : 'Set API key'}
          </span>
        </button>
      </div>
    </div>
  )
}

export default function Layout() {
  const { apiKey } = useApiKey()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [keyModalOpen, setKeyModalOpen] = useState(false)

  return (
    <div className="flex h-screen bg-gray-50 overflow-hidden">
      {/* Desktop sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-52 bg-gray-900 shrink-0">
        <Sidebar onKeyClick={() => setKeyModalOpen(true)} />
      </aside>

      {/* Mobile sidebar overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true">
          <div className="absolute inset-0 bg-black/50" onClick={() => setMobileOpen(false)} />
          <aside className="relative flex flex-col w-52 h-full bg-gray-900 z-50">
            <button
              className="absolute top-3 right-3 text-gray-400 hover:text-white p-1"
              onClick={() => setMobileOpen(false)}
              aria-label="Close menu"
            >
              <X size={18} />
            </button>
            <Sidebar
              onKeyClick={() => { setMobileOpen(false); setKeyModalOpen(true) }}
              onNavClick={() => setMobileOpen(false)}
            />
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        {/* Mobile top bar */}
        <header className="lg:hidden flex items-center h-12 px-3 bg-gray-900 text-white shrink-0 gap-3">
          <button
            onClick={() => setMobileOpen(true)}
            className="text-gray-300 hover:text-white p-1"
            aria-label="Open menu"
          >
            <Menu size={20} />
          </button>
          <span className="text-sm font-semibold flex items-center gap-2">
            <Activity size={15} className="text-emerald-400" />
            ReliableFlow
          </span>
          <span
            className={`text-xs px-2 py-0.5 rounded-full ${
              apiKey ? 'bg-emerald-500/20 text-emerald-200' : 'bg-amber-500/20 text-amber-200'
            }`}
          >
            {apiKey ? 'live' : 'mock'}
          </span>
          <button
            onClick={() => setKeyModalOpen(true)}
            className="ml-auto text-gray-400 hover:text-white p-1"
            aria-label="API key"
          >
            <Key size={16} />
          </button>
        </header>

        {!apiKey && <MockBanner onConfigureClick={() => setKeyModalOpen(true)} />}

        <main className="flex-1 overflow-x-hidden overflow-y-auto">
          <Outlet />
        </main>
      </div>

      {keyModalOpen && <ApiKeyModal onClose={() => setKeyModalOpen(false)} />}
    </div>
  )
}
