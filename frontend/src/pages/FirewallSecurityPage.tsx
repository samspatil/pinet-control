import { useEffect, useState } from 'react'
import {
  Activity,
  ArrowDownToLine,
  ArrowRight,
  Check,
  CircleHelp,
  Clock3,
  Globe2,
  Info,
  LockKeyhole,
  Network,
  RefreshCw,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Wifi,
  X,
} from 'lucide-react'

type CheckState = 'configured' | 'not_configured' | 'unknown'

interface SecurityCheck {
  state: CheckState
  detail: string
}

interface FirewallRule {
  packets: number
  bytes: number
  target: string
  protocol: string
  input_interface: string
  output_interface: string
  source: string
  destination: string
}

interface SecurityStatus {
  updated_at: string
  kill_switch: {
    rules_configured: boolean | null
    effective_leak_prevention_verified: boolean
    detail: string
    hotspot_to_vpn: SecurityCheck
    vpn_to_hotspot_established: SecurityCheck
    hotspot_to_other_interfaces_blocked: SecurityCheck
    vpn_nat: SecurityCheck
    dns_redirection: SecurityCheck
    ipv4_forwarding: SecurityCheck
    ipv6_forwarding_protection: SecurityCheck
  }
  forwarding_rules: FirewallRule[] | null
  nat_rules: string[] | null
  ipv6_forwarding_rules: string[] | null
  blocked_packets: number | null
  blocked_bytes: number | null
}

const checkItems: Array<[string, keyof SecurityStatus['kill_switch']]> = [
  ['Hotspot → VPN forwarding', 'hotspot_to_vpn'],
  ['VPN → Hotspot established traffic', 'vpn_to_hotspot_established'],
  ['Block hotspot to other interfaces', 'hotspot_to_other_interfaces_blocked'],
  ['VPN NAT', 'vpn_nat'],
  ['DNS redirection', 'dns_redirection'],
  ['IPv4 forwarding', 'ipv4_forwarding'],
  ['IPv6 forwarding protection', 'ipv6_forwarding_protection'],
]

function countText(value: number | null): string {
  return value === null ? 'Unavailable' : value.toLocaleString()
}

function statusLabel(state: CheckState): string {
  if (state === 'configured') return 'Configured'
  if (state === 'not_configured') return 'Needs review'
  return 'Unknown'
}

function StateIcon({ state }: { state: CheckState }) {
  if (state === 'configured') return <Check size={15} aria-hidden="true" />
  if (state === 'not_configured') return <X size={15} aria-hidden="true" />
  return <CircleHelp size={15} aria-hidden="true" />
}

function RuleCheck({ title, check }: { title: string; check: SecurityCheck }) {
  return (
    <div className={`check-row state-${check.state}`}>
      <span className="check-icon"><StateIcon state={check.state} /></span>
      <span className="check-copy"><strong>{title}</strong><small>{check.detail}</small></span>
      <span className="check-state-label">{statusLabel(check.state)}</span>
    </div>
  )
}

function RuleList({ rules }: { rules: string[] | null }) {
  if (rules === null) return <div className="rule-list-empty">Rules unavailable</div>
  if (rules.length === 0) return <div className="rule-list-empty">No rules found</div>
  return (
    <div className="raw-rule-list">
      {rules.map((rule, index) => <code key={`${index}-${rule}`}>{rule}</code>)}
    </div>
  )
}

async function requestSecurityStatus(): Promise<SecurityStatus> {
  const response = await fetch('/api/security/status')
  if (!response.ok) {
    throw new Error(`Security status request failed (${response.status}).`)
  }
  return (await response.json()) as SecurityStatus
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Unable to load firewall status.'
}

export default function FirewallSecurityPage() {
  const [status, setStatus] = useState<SecurityStatus | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [refreshing, setRefreshing] = useState(false)

  const refresh = async () => {
    setRefreshing(true)
    try {
      setStatus(await requestSecurityStatus())
      setError(null)
    } catch (requestError) {
      setError(errorMessage(requestError))
    } finally {
      setRefreshing(false)
    }
  }

  useEffect(() => {
    let active = true
    const updateStatus = () => {
      void requestSecurityStatus()
        .then((result) => {
          if (active) {
            setStatus(result)
            setError(null)
          }
        })
        .catch((requestError: unknown) => {
          if (active) setError(errorMessage(requestError))
        })
    }

    updateStatus()
    const timer = window.setInterval(updateStatus, 30_000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [])

  const ruleConfig = status?.kill_switch.rules_configured
  const summaryState: CheckState =
    ruleConfig === true
      ? 'configured'
      : ruleConfig === false
        ? 'not_configured'
        : 'unknown'
  const isLoading = !status && !error
  const killSwitchLabel = isLoading
    ? 'Checking…'
    : ruleConfig === true
      ? 'Rules configured'
      : ruleConfig === false
        ? 'Needs attention'
        : 'Status unavailable'
  const ipv6State = status?.kill_switch.ipv6_forwarding_protection.state ?? 'unknown'
  const dnsState = status?.kill_switch.dns_redirection.state ?? 'unknown'

  return (
    <div className="security-shell">
      <aside className="sidebar">
        <a className="brand" href="/" aria-label="PiNet Control home">
          <span className="brand-mark"><Shield size={19} /></span>
          <span><strong>PiNet</strong><small>CONTROL CENTER</small></span>
        </a>
        <div className="nav-caption">MONITORING</div>
        <nav aria-label="Main navigation">
          <a className="nav-item" href="/"><Activity size={17} /> Overview</a>
          <a className="nav-item nav-active" href="/security">
            <LockKeyhole size={17} /> Firewall &amp; Security
          </a>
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
          <div className="breadcrumb"><a href="/">Monitoring</a><span>/</span><strong>Firewall &amp; Security</strong></div>
          <div className="topbar-actions">
            <span className="live-indicator"><i /> LIVE MONITORING</span>
            <button type="button" className="refresh-button" onClick={() => void refresh()} disabled={refreshing}>
              <RefreshCw size={15} className={refreshing ? 'spinning' : ''} /> Refresh
            </button>
          </div>
        </header>

        <div className="page-content">
          <section className="page-title-row">
            <div>
              <div className="eyebrow"><ShieldCheck size={14} /> NETWORK PROTECTION</div>
              <h1>Firewall &amp; Security</h1>
              <p>Review how traffic is routed, filtered, and protected.</p>
            </div>
            <div className="updated-time"><Clock3 size={14} /> Updated {status ? new Date(status.updated_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '—'}</div>
          </section>

          {error && (
            <div className="error-banner" role="alert">
              <ShieldAlert size={18} />
              <div><strong>Could not refresh security status</strong><span>{error}</span></div>
              <button type="button" onClick={() => void refresh()}>Try again</button>
            </div>
          )}

          <section className="summary-grid" aria-label="Security summary">
            <article className={`summary-card summary-primary state-${summaryState}`}>
              <div className="summary-icon"><ShieldCheck size={19} /></div>
              <div className="summary-copy"><span>KILL SWITCH</span><strong>{killSwitchLabel}</strong><small>Passive rule and forwarding checks</small></div>
              <span className={`summary-badge badge-${summaryState}`}>{statusLabel(summaryState)}</span>
            </article>
            <article className="summary-card">
              <div className="summary-icon icon-blue"><Network size={18} /></div>
              <div className="summary-copy"><span>IPV6 PROTECTION</span><strong>{statusLabel(ipv6State)}</strong><small>Forwarding and filter state</small></div>
            </article>
            <article className="summary-card">
              <div className="summary-icon icon-violet"><Globe2 size={18} /></div>
              <div className="summary-copy"><span>DNS REDIRECTION</span><strong>{statusLabel(dnsState)}</strong><small>Hotspot DNS traffic policy</small></div>
            </article>
            <article className="summary-card">
              <div className="summary-icon icon-amber"><ArrowDownToLine size={18} /></div>
              <div className="summary-copy"><span>BLOCKED PACKETS</span><strong className="metric-number">{countText(status?.blocked_packets ?? null)}</strong><small>{status?.blocked_bytes === null || status?.blocked_bytes === undefined ? 'DROP / REJECT counters' : `${countText(status.blocked_bytes)} bytes counted`}</small></div>
            </article>
          </section>

          <section className="panel checks-panel">
            <div className="panel-heading">
              <span className="panel-heading-icon"><LockKeyhole size={17} /></span>
              <div><h2>Security indicators</h2><p>Expected rules and forwarding settings, inspected read-only.</p></div>
              <span className={`summary-badge badge-${summaryState}`}>{statusLabel(summaryState)}</span>
            </div>
            <div className="checks-grid">
              {status
                ? checkItems.map(([title, key]) => (
                    <RuleCheck key={key} title={title} check={status.kill_switch[key] as SecurityCheck} />
                  ))
                : <div className="loading-inline">{isLoading ? 'Reading firewall status…' : 'No security data available.'}</div>}
            </div>
            <div className="verification-note"><Info size={16} /><span>Passive rule inspection checks configuration only. It does not prove that traffic cannot leak outside the VPN.</span></div>
          </section>

          <section className="panel traffic-panel">
            <div className="panel-heading">
              <span className="panel-heading-icon"><Wifi size={17} /></span>
              <div><h2>Expected traffic path</h2><p>Hotspot traffic should be forwarded only through the VPN tunnel.</p></div>
              <span className="route-status"><i /> Rule-based view</span>
            </div>
            <div className="traffic-flow">
              <div className="flow-node"><span className="flow-icon"><Wifi size={20} /></span><span><strong>Hotspot</strong><small>wlx6c4cbcb998d9</small></span></div>
              <div className="flow-connector"><span>FORWARD + NAT</span><i><ArrowRight size={17} /></i></div>
              <div className="flow-node"><span className="flow-icon flow-vpn"><ShieldCheck size={20} /></span><span><strong>Proton VPN</strong><small>protonvpn</small></span></div>
              <div className="flow-connector"><span>ENCRYPTED TUNNEL</span><i><ArrowRight size={17} /></i></div>
              <div className="flow-node"><span className="flow-icon flow-internet"><Globe2 size={20} /></span><span><strong>Internet</strong><small>Protection not leak-tested</small></span></div>
            </div>
          </section>

          <section className="rules-section">
            <div className="section-heading"><div><h2>Active firewall rules</h2><p>Current rules and counters reported by the host.</p></div><span className="read-only-tag">READ ONLY</span></div>
            <div className="rules-grid">
              <article className="panel rules-card">
                <div className="rules-heading"><div><h3>Forwarding rules</h3><span>IPv4 · FORWARD</span></div><b>{status?.forwarding_rules?.length ?? '—'} rules</b></div>
                <div className="table-scroll">
                  <table>
                    <thead><tr><th>Target</th><th>In → Out</th><th>Source</th><th>Packets</th></tr></thead>
                    <tbody>
                      {status?.forwarding_rules?.map((rule, index) => (
                        <tr key={`${rule.target}-${index}`}>
                          <td><span className={`target-tag target-${rule.target.toLowerCase()}`}>{rule.target}</span></td>
                          <td className="interface-cell">{rule.input_interface} → {rule.output_interface}</td>
                          <td>{rule.source}</td>
                          <td>{rule.packets.toLocaleString()}</td>
                        </tr>
                      ))}
                      {status?.forwarding_rules?.length === 0 && <tr><td className="empty-row" colSpan={4}>No forwarding rules found.</td></tr>}
                      {status?.forwarding_rules === null && <tr><td className="empty-row" colSpan={4}>Could not read forwarding rules.</td></tr>}
                      {!status && <tr><td className="empty-row" colSpan={4}>{isLoading ? 'Loading rules…' : 'No data available.'}</td></tr>}
                    </tbody>
                  </table>
                </div>
                <div className="blocked-counter"><span><ArrowDownToLine size={14} /> DROP / REJECT packets</span><strong>{countText(status?.blocked_packets ?? null)}</strong></div>
              </article>
              <article className="panel rules-card">
                <div className="rules-heading"><div><h3>NAT rules</h3><span>IPv4 · nat table</span></div><b>{status?.nat_rules?.length ?? '—'} rules</b></div>
                <RuleList rules={status?.nat_rules ?? null} />
              </article>
              <article className="panel rules-card">
                <div className="rules-heading"><div><h3>IPv6 forwarding rules</h3><span>FORWARD chain</span></div><b>{status?.ipv6_forwarding_rules?.length ?? '—'} rules</b></div>
                <RuleList rules={status?.ipv6_forwarding_rules ?? null} />
              </article>
            </div>
          </section>

          <footer className="page-footer"><span><ShieldCheck size={14} /> PiNet Control monitors without modifying firewall rules.</span><span><Activity size={14} /> Auto-refresh every 30 seconds</span></footer>
        </div>
      </main>
    </div>
  )
}
