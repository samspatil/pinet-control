import { ArrowRight, Cpu, LockKeyhole, Router, Shield } from 'lucide-react'
import MonitoringLayout from '../components/MonitoringLayout'

const monitorLinks = [
  {
    href: '/devices',
    title: 'Device monitor',
    description: 'Review connected clients, addresses, and signal information.',
    icon: Router,
  },
  {
    href: '/system',
    title: 'System monitor',
    description: 'Inspect hardware usage, network counters, and services.',
    icon: Cpu,
  },
  {
    href: '/vpn',
    title: 'VPN monitor',
    description: 'Check the WireGuard tunnel and network connectivity.',
    icon: Shield,
  },
  {
    href: '/security',
    title: 'Firewall & Security',
    description: 'Review firewall rules and passive protection indicators.',
    icon: LockKeyhole,
  },
]

export default function OverviewPage() {
  return (
    <MonitoringLayout
      activePage="overview"
      onRefresh={() => window.location.reload()}
      refreshing={false}
      updatedAt={null}
    >
      <section className="page-title-row">
        <div>
          <div className="eyebrow"><Shield size={14} /> PINET CONTROL</div>
          <h1>Network overview</h1>
          <p>Monitor your Raspberry Pi network and review its protection status.</p>
        </div>
      </section>
      <section className="overview-grid" aria-label="Monitoring pages">
        {monitorLinks.map(({ href, title, description, icon: Icon }) => (
          <a className="overview-card panel" href={href} key={href}>
            <span className="panel-heading-icon"><Icon size={18} /></span>
            <span className="overview-card-copy"><strong>{title}</strong><small>{description}</small></span>
            <ArrowRight size={16} className="overview-arrow" />
          </a>
        ))}
      </section>
    </MonitoringLayout>
  )
}
