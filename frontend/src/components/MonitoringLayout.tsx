import type { ReactNode } from 'react'
import {
  Activity,
  Cpu,
  LockKeyhole,
  RefreshCw,
  Router,
  Shield,
} from 'lucide-react'

export type MonitoringPage = 'overview' | 'devices' | 'system' | 'vpn' | 'security'

interface MonitoringLayoutProps {
  activePage: MonitoringPage
  children: ReactNode
  onRefresh: () => void
  refreshing: boolean
  updatedAt: Date | null
}

const navigation: Array<{
  id: MonitoringPage
  label: string
  href: string
  icon: typeof Activity
}> = [
  { id: 'overview', label: 'Overview', href: '/', icon: Activity },
  { id: 'devices', label: 'Device monitor', href: '/devices', icon: Router },
  { id: 'system', label: 'System monitor', href: '/system', icon: Cpu },
  { id: 'vpn', label: 'VPN monitor', href: '/vpn', icon: Shield },
  { id: 'security', label: 'Firewall & Security', href: '/security', icon: LockKeyhole },
]

export default function MonitoringLayout({
  activePage,
  children,
  onRefresh,
  refreshing,
  updatedAt,
}: MonitoringLayoutProps) {
  return (
    <div className="security-shell">
      <aside className="sidebar">
        <a className="brand" href="/" aria-label="PiNet Control home">
          <span className="brand-mark"><Shield size={19} /></span>
          <span><strong>PiNet</strong><small>CONTROL CENTER</small></span>
        </a>
        <div className="nav-caption">MONITORING</div>
        <nav aria-label="Main navigation">
          {navigation.map(({ id, label, href, icon: Icon }) => (
            <a
              className={`nav-item${activePage === id ? ' nav-active' : ''}`}
              href={href}
              key={id}
              aria-current={activePage === id ? 'page' : undefined}
            >
              <Icon size={17} /> {label}
            </a>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="monitor-status">
            <span className="monitor-dot" />
            <span><strong>Read-only monitor</strong><small>Configuration is unchanged</small></span>
          </div>
          <span className="sidebar-version">PINET CONTROL <i>·</i> v0.1</span>
        </div>
      </aside>

      <main className="security-main">
        <header className="topbar">
          <div className="breadcrumb">
            <a href="/">Monitoring</a><span>/</span><strong>{navigation.find((item) => item.id === activePage)?.label}</strong>
          </div>
          <div className="topbar-actions">
            <span className="live-indicator"><i /> LIVE MONITORING</span>
            <button
              type="button"
              className="refresh-button"
              onClick={onRefresh}
              disabled={refreshing}
            >
              <RefreshCw size={15} className={refreshing ? 'spinning' : ''} />
              Refresh
            </button>
          </div>
        </header>
        <div className="page-content">
          {updatedAt && (
            <div className="page-updated">
              <span>Last updated {updatedAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
            </div>
          )}
          {children}
        </div>
      </main>
    </div>
  )
}
