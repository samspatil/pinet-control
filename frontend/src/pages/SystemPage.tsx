import type { ReactNode } from 'react'
import {
  Activity,
  AlertTriangle,
  Cpu,
  HardDrive,
  MemoryStick,
  Network,
  Server,
  Thermometer,
} from 'lucide-react'
import MonitoringLayout from '../components/MonitoringLayout'
import usePollingApi from '../hooks/usePollingApi'

interface ResourceMetrics {
  used_bytes: number
  total_bytes: number
  usage_percent: number
}

interface SystemMetrics {
  cpu: { utilization_percent: number; temperature_c: number | null }
  memory: ResourceMetrics
  disk: ResourceMetrics
  uptime_seconds: number
  network_interfaces: Array<{
    name: string
    bytes_sent: number
    bytes_received: number
    packets_sent: number
    packets_received: number
  }>
  services: Array<{
    name: string
    active_state: string
    enabled_state: string
    last_state_change: string | null
    detail: string | null
  }>
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  const units = ['KB', 'MB', 'GB', 'TB']
  let value = bytes / 1024
  let unitIndex = 0
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024
    unitIndex += 1
  }
  return `${value.toFixed(1)} ${units[unitIndex]}`
}

function formatUptime(seconds: number): string {
  const days = Math.floor(seconds / 86400)
  const hours = Math.floor((seconds % 86400) / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  return days > 0 ? `${days}d ${hours}h ${minutes}m` : `${hours}h ${minutes}m`
}

function formatStateChange(value: string | null): string {
  if (!value) return 'Unavailable'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString()
}

function ResourceCard({
  icon,
  label,
  metrics,
}: {
  icon: ReactNode
  label: string
  metrics: ResourceMetrics
}) {
  const percent = Math.max(0, Math.min(100, metrics.usage_percent))
  return (
    <article className="summary-card resource-card">
      <div className="summary-icon icon-blue">{icon}</div>
      <div className="summary-copy resource-copy">
        <span>{label}</span>
        <strong>{percent.toFixed(1)}%</strong>
        <small>{formatBytes(metrics.used_bytes)} of {formatBytes(metrics.total_bytes)}</small>
        <div className="resource-track" aria-label={`${label} usage ${percent.toFixed(1)} percent`}>
          <span style={{ width: `${percent}%` }} />
        </div>
      </div>
    </article>
  )
}

function SystemPage() {
  const { data, error, loading, refreshing, updatedAt, refresh } =
    usePollingApi<SystemMetrics>('/api/system')

  return (
    <MonitoringLayout
      activePage="system"
      onRefresh={() => void refresh()}
      refreshing={refreshing}
      updatedAt={updatedAt}
    >
      <section className="page-title-row">
        <div>
          <div className="eyebrow"><Activity size={14} /> HOST HEALTH</div>
          <h1>System monitor</h1>
          <p>Hardware utilization, network interface counters, and monitored services.</p>
        </div>
      </section>

      {error && (
        <div className="error-banner" role="alert">
          <AlertTriangle size={18} />
          <div><strong>Could not load system status</strong><span>{error}</span></div>
          <button type="button" onClick={() => void refresh()}>Try again</button>
        </div>
      )}

      <section className="summary-grid system-summary" aria-label="Hardware metrics">
        <article className="summary-card">
          <div className="summary-icon"><Cpu size={18} /></div>
          <div className="summary-copy"><span>CPU UTILIZATION</span><strong>{data ? `${data.cpu.utilization_percent.toFixed(1)}%` : loading ? 'Loading…' : '—'}</strong><small>Current processor use</small></div>
        </article>
        <article className="summary-card">
          <div className="summary-icon icon-amber"><Thermometer size={18} /></div>
          <div className="summary-copy"><span>CPU TEMPERATURE</span><strong>{data?.cpu.temperature_c === null ? 'Unavailable' : data ? `${data.cpu.temperature_c.toFixed(1)}°C` : loading ? 'Loading…' : '—'}</strong><small>Host sensor reading</small></div>
        </article>
        {data && <ResourceCard icon={<MemoryStick size={18} />} label="RAM USAGE" metrics={data.memory} />}
        {data && <ResourceCard icon={<HardDrive size={18} />} label="DISK USAGE" metrics={data.disk} />}
        <article className="summary-card">
          <div className="summary-icon icon-violet"><Server size={18} /></div>
          <div className="summary-copy"><span>SYSTEM UPTIME</span><strong>{data ? formatUptime(data.uptime_seconds) : loading ? 'Loading…' : '—'}</strong><small>Since the last boot</small></div>
        </article>
      </section>

      <section className="panel system-panel">
        <div className="panel-heading">
          <span className="panel-heading-icon"><Server size={17} /></span>
          <div><h2>Monitored services</h2><p>Active state, enabled state, and last state change when available.</p></div>
        </div>
        <div className="table-scroll">
          <table>
            <thead><tr><th>Service</th><th>Active state</th><th>Enabled state</th><th>Last state change</th></tr></thead>
            <tbody>
              {data?.services.map((service) => (
                <tr key={service.name}>
                  <td className="device-name">{service.name}</td>
                  <td><span className={`service-state state-${service.active_state.replace(/[^a-z0-9-]/gi, '-')}`}>{service.active_state}</span></td>
                  <td>{service.enabled_state}</td>
                  <td>{formatStateChange(service.last_state_change)}</td>
                </tr>
              ))}
              {data?.services.length === 0 && <tr><td className="empty-row" colSpan={4}>No service status is available.</td></tr>}
              {!data && <tr><td className="empty-row" colSpan={4}>{loading ? 'Loading service status…' : 'No system data available.'}</td></tr>}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel system-panel">
        <div className="panel-heading">
          <span className="panel-heading-icon"><Network size={17} /></span>
          <div><h2>Network interfaces</h2><p>Traffic counters reported by each interface.</p></div>
        </div>
        <div className="table-scroll">
          <table>
            <thead><tr><th>Interface</th><th>Received</th><th>Sent</th><th>Packets received</th><th>Packets sent</th></tr></thead>
            <tbody>
              {data?.network_interfaces.map((network) => (
                <tr key={network.name}>
                  <td className="device-name">{network.name}</td>
                  <td>{formatBytes(network.bytes_received)}</td>
                  <td>{formatBytes(network.bytes_sent)}</td>
                  <td>{network.packets_received.toLocaleString()}</td>
                  <td>{network.packets_sent.toLocaleString()}</td>
                </tr>
              ))}
              {data?.network_interfaces.length === 0 && <tr><td className="empty-row" colSpan={5}>No network interfaces found.</td></tr>}
              {!data && <tr><td className="empty-row" colSpan={5}>{loading ? 'Loading interface counters…' : 'No system data available.'}</td></tr>}
            </tbody>
          </table>
        </div>
      </section>
      <footer className="page-footer"><span><Activity size={14} /> Metrics are read-only snapshots from the host.</span><span>Auto-refresh every 30 seconds</span></footer>
    </MonitoringLayout>
  )
}

export default SystemPage
