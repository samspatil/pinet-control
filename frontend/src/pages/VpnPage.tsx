import {
  AlertTriangle,
  ArrowDownToLine,
  ArrowUpFromLine,
  CheckCircle2,
  CircleHelp,
  Globe2,
  LockKeyhole,
  Shield,
  Timer,
  Wifi,
  XCircle,
} from 'lucide-react'
import MonitoringLayout from '../components/MonitoringLayout'
import usePollingApi from '../hooks/usePollingApi'

interface VpnStatus {
  connected: boolean
  interface: string
  interface_exists: boolean | null
  interface_up: boolean | null
  endpoint: { ip: string; port: number } | null
  latest_handshake: string | null
  handshake_age_seconds: number | null
  received_bytes: number
  transmitted_bytes: number
  tunnel_uptime_seconds: number | null
  public_ipv4: string | null
  dns: {
    configured_resolvers: string[]
    tested_hostname: string
    resolved: boolean | null
    detail: string | null
  }
  connectivity: {
    tested: boolean
    connected_through_vpn: boolean | null
    route_uses_vpn_interface: boolean | null
    detail: string | null
  }
  kill_switch: {
    rules_configured: boolean | null
    effective_leak_prevention_verified: boolean
    detail: string
  }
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

function formatDuration(seconds: number | null): string {
  if (seconds === null) return 'Unavailable'
  const days = Math.floor(seconds / 86400)
  const hours = Math.floor((seconds % 86400) / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const remainder = seconds % 60
  return days > 0
    ? `${days}d ${hours}h ${minutes}m`
    : hours > 0
      ? `${hours}h ${minutes}m`
      : `${minutes}m ${remainder}s`
}

function formatAge(seconds: number | null): string {
  if (seconds === null) return 'No handshake reported'
  if (seconds < 60) return `${seconds}s ago`
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  return `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m ago`
}

function CheckIcon({ value }: { value: boolean | null }) {
  if (value === true) return <CheckCircle2 size={16} />
  if (value === false) return <XCircle size={16} />
  return <CircleHelp size={16} />
}

function checkText(value: boolean | null): string {
  return value === true ? 'Passed' : value === false ? 'Failed' : 'Unknown'
}

function VpnPage() {
  const { data, error, loading, refreshing, updatedAt, refresh } =
    usePollingApi<VpnStatus>('/api/vpn/status')
  const connectionState = data?.connected ? 'Connected' : data ? 'Disconnected' : loading ? 'Checking…' : 'Unavailable'

  return (
    <MonitoringLayout
      activePage="vpn"
      onRefresh={() => void refresh()}
      refreshing={refreshing}
      updatedAt={updatedAt}
    >
      <section className="page-title-row">
        <div>
          <div className="eyebrow"><Shield size={14} /> TUNNEL STATUS</div>
          <h1>VPN monitor</h1>
          <p>WireGuard tunnel state, traffic, and network checks.</p>
        </div>
      </section>

      {error && (
        <div className="error-banner" role="alert">
          <AlertTriangle size={18} />
          <div><strong>Could not load VPN status</strong><span>{error}</span></div>
          <button type="button" onClick={() => void refresh()}>Try again</button>
        </div>
      )}

      <section className="vpn-connection-panel panel">
        <span className={`vpn-status-icon ${data?.connected ? 'vpn-connected' : 'vpn-disconnected'}`}>
          <Shield size={22} />
        </span>
        <div className="vpn-connection-copy">
          <span>WIREGUARD CONNECTION</span>
          <strong>{connectionState}</strong>
          <small>{data ? `${data.interface}${data.endpoint ? ` · ${data.endpoint.ip}:${data.endpoint.port}` : ''}` : 'Connection details unavailable'}</small>
        </div>
        <span className={`connection-indicator ${data?.connected ? 'is-connected' : 'is-disconnected'}`}>
          {data?.connected ? <Wifi size={14} /> : <XCircle size={14} />}
          {data?.connected ? 'Tunnel up' : 'Tunnel down'}
        </span>
      </section>

      <section className="summary-grid vpn-summary" aria-label="VPN connection metrics">
        <article className="summary-card">
          <div className="summary-icon icon-blue"><ArrowDownToLine size={18} /></div>
          <div className="summary-copy"><span>DATA RECEIVED</span><strong>{data ? formatBytes(data.received_bytes) : loading ? 'Loading…' : '—'}</strong><small>WireGuard transfer counter</small></div>
        </article>
        <article className="summary-card">
          <div className="summary-icon icon-violet"><ArrowUpFromLine size={18} /></div>
          <div className="summary-copy"><span>DATA TRANSMITTED</span><strong>{data ? formatBytes(data.transmitted_bytes) : loading ? 'Loading…' : '—'}</strong><small>WireGuard transfer counter</small></div>
        </article>
        <article className="summary-card">
          <div className="summary-icon"><Timer size={18} /></div>
          <div className="summary-copy"><span>TUNNEL UPTIME</span><strong>{data ? formatDuration(data.tunnel_uptime_seconds) : loading ? 'Loading…' : '—'}</strong><small>Current interface session</small></div>
        </article>
        <article className="summary-card">
          <div className="summary-icon icon-amber"><Globe2 size={18} /></div>
          <div className="summary-copy"><span>PUBLIC IPV4</span><strong>{data?.public_ipv4 ?? (loading ? 'Checking…' : 'Unavailable')}</strong><small>Observed public address</small></div>
        </article>
      </section>

      <section className="vpn-detail-grid">
        <article className="panel vpn-detail-panel">
          <div className="panel-heading">
            <span className="panel-heading-icon"><Timer size={17} /></span>
            <div><h2>Peer and interface</h2><p>WireGuard status reported by the host.</p></div>
          </div>
          <dl className="vpn-detail-list">
            <div><dt>Interface</dt><dd>{data?.interface ?? '—'}</dd></div>
            <div><dt>Interface exists</dt><dd>{data?.interface_exists === null || data?.interface_exists === undefined ? 'Unknown' : data.interface_exists ? 'Yes' : 'No'}</dd></div>
            <div><dt>Interface state</dt><dd>{data?.interface_up === null || data?.interface_up === undefined ? 'Unknown' : data.interface_up ? 'Up' : 'Down'}</dd></div>
            <div><dt>Endpoint</dt><dd>{data?.endpoint ? `${data.endpoint.ip}:${data.endpoint.port}` : 'Unavailable'}</dd></div>
            <div><dt>Latest handshake</dt><dd>{data?.latest_handshake ? new Date(data.latest_handshake).toLocaleString() : 'Unavailable'}</dd></div>
            <div><dt>Handshake age</dt><dd>{data ? formatAge(data.handshake_age_seconds) : '—'}</dd></div>
          </dl>
        </article>

        <article className="panel vpn-detail-panel">
          <div className="panel-heading">
            <span className="panel-heading-icon"><Globe2 size={17} /></span>
            <div><h2>Network checks</h2><p>DNS resolution and VPN route verification.</p></div>
          </div>
          <div className="vpn-check-list">
            <div className="vpn-check-row">
              <span className={`vpn-check-icon check-${data?.dns.resolved === true ? 'pass' : data?.dns.resolved === false ? 'fail' : 'unknown'}`}><CheckIcon value={data?.dns.resolved ?? null} /></span>
              <span><strong>DNS resolver check</strong><small>{data ? data.dns.detail || `Tested ${data.dns.tested_hostname} · resolvers: ${data.dns.configured_resolvers.join(', ') || 'none reported'}` : 'Waiting for status'}</small></span>
              <b>{data ? checkText(data.dns.resolved) : '—'}</b>
            </div>
            <div className="vpn-check-row">
              <span className={`vpn-check-icon check-${data?.connectivity.connected_through_vpn === true ? 'pass' : data?.connectivity.connected_through_vpn === false ? 'fail' : 'unknown'}`}><CheckIcon value={data?.connectivity.connected_through_vpn ?? null} /></span>
              <span><strong>VPN connectivity test</strong><small>{data ? data.connectivity.detail || 'Connectivity test result' : 'Waiting for status'}</small></span>
              <b>{data ? checkText(data.connectivity.connected_through_vpn) : '—'}</b>
            </div>
            <div className="vpn-check-row">
              <span className={`vpn-check-icon check-${data?.connectivity.route_uses_vpn_interface === true ? 'pass' : data?.connectivity.route_uses_vpn_interface === false ? 'fail' : 'unknown'}`}><CheckIcon value={data?.connectivity.route_uses_vpn_interface ?? null} /></span>
              <span><strong>Route uses VPN interface</strong><small>{data?.connectivity.tested ? 'Route check was performed' : 'Route check unavailable'}</small></span>
              <b>{data ? checkText(data.connectivity.route_uses_vpn_interface) : '—'}</b>
            </div>
            <div className="vpn-check-row">
              <span className={`vpn-check-icon check-${data?.kill_switch.rules_configured === true ? 'pass' : data?.kill_switch.rules_configured === false ? 'fail' : 'unknown'}`}><CheckIcon value={data?.kill_switch.rules_configured ?? null} /></span>
              <span><strong>Kill-switch rules</strong><small>{data?.kill_switch.detail || 'Rule check unavailable'}</small></span>
              <b>{data ? checkText(data.kill_switch.rules_configured) : '—'}</b>
            </div>
          </div>
          {data && !data.kill_switch.effective_leak_prevention_verified && (
            <div className="verification-note"><LockKeyhole size={15} /><span>Configured rules do not prove leak prevention. Review the <a href="/security">Firewall &amp; Security page</a> for detailed passive checks.</span></div>
          )}
        </article>
      </section>
      <footer className="page-footer"><span><Shield size={14} /> Read-only status; this page does not change VPN configuration.</span><span>Auto-refresh every 30 seconds</span></footer>
    </MonitoringLayout>
  )
}

export default VpnPage
