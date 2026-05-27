import { Routes, Route, NavLink, useLocation } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { useEffect } from 'react'
import {
  Bot, GitBranch, Activity, MessageSquare, LayoutTemplate,
  Zap, Wifi, WifiOff
} from 'lucide-react'
import { useStore } from './store'
import { useWebSocket } from './hooks/useWebSocket'
import AgentsPage from './pages/AgentsPage'
import WorkflowsPage from './pages/WorkflowsPage'
import MonitorPage from './pages/MonitorPage'
import MessagesPage from './pages/MessagesPage'
import TemplatesPage from './pages/TemplatesPage'

const NAV = [
  { to: '/',           icon: Bot,            label: 'Agents'    },
  { to: '/workflows',  icon: GitBranch,      label: 'Workflows' },
  { to: '/monitor',    icon: Activity,       label: 'Monitor'   },
  { to: '/messages',   icon: MessageSquare,  label: 'Messages'  },
  { to: '/templates',  icon: LayoutTemplate, label: 'Templates' },
]

export default function App() {
  useWebSocket()
  const { fetchAgents, fetchWorkflows, fetchExecutions, fetchMessages, wsConnected } = useStore()
  const location = useLocation()

  useEffect(() => {
    fetchAgents()
    fetchWorkflows()
    fetchExecutions()
    fetchMessages()
  }, [])

  return (
    <div className="flex h-full">
      {/* Sidebar */}
      <aside style={{ width: 220, background: 'var(--surface)', borderRight: '1px solid var(--border)', display: 'flex', flexDirection: 'column' }}>
        {/* Logo */}
        <div style={{ padding: '24px 20px 16px', borderBottom: '1px solid var(--border)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{ width: 34, height: 34, borderRadius: 8, background: 'var(--brand)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16 }}>
              <Zap size={18} color="#fff" />
            </div>
            <div>
              <div style={{ fontFamily: 'Syne, sans-serif', fontWeight: 700, fontSize: 16, color: 'var(--text-primary)', lineHeight: 1 }}>Yuno AI</div>
              <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 2, letterSpacing: '0.05em' }}>ORCHESTRATION</div>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav style={{ flex: 1, padding: '12px 10px' }}>
          {NAV.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              style={({ isActive }) => ({
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                padding: '9px 12px',
                borderRadius: 8,
                marginBottom: 2,
                fontSize: 14,
                fontWeight: 500,
                textDecoration: 'none',
                transition: 'all 0.15s',
                color: isActive ? '#fff' : 'var(--text-secondary)',
                background: isActive ? 'var(--brand)' : 'transparent',
              })}
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* WS status */}
        <div style={{ padding: '12px 20px', borderTop: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, color: wsConnected ? 'var(--accent)' : 'var(--text-muted)' }}>
          {wsConnected ? <Wifi size={12} /> : <WifiOff size={12} />}
          {wsConnected ? 'Live' : 'Connecting...'}
        </div>
      </aside>

      {/* Main content */}
      <main style={{ flex: 1, overflow: 'auto', background: 'var(--bg)' }}>
        <Routes>
          <Route path="/" element={<AgentsPage />} />
          <Route path="/workflows" element={<WorkflowsPage />} />
          <Route path="/workflows/:id" element={<WorkflowsPage />} />
          <Route path="/monitor" element={<MonitorPage />} />
          <Route path="/messages" element={<MessagesPage />} />
          <Route path="/templates" element={<TemplatesPage />} />
        </Routes>
      </main>

      <Toaster
        position="bottom-right"
        toastOptions={{
          style: { background: 'var(--surface-2)', color: 'var(--text-primary)', border: '1px solid var(--border)', fontSize: 13 },
        }}
      />
    </div>
  )
}
