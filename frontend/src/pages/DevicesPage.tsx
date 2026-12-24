import { AlertTriangle, Router, Signal, Wifi, WifiOff } from 'lucide-react'
import MonitoringLayout from '../components/MonitoringLayout'
import usePollingApi from '../hooks/usePollingApi'

interface Device {
  mac: string
  ip: string | null
  name: string | null
  connected: boolean
  signal_dbm: number | null
}

function DevicesPage() {
  const { data: devices, error, loading, refreshing, updatedAt, refresh } =
    usePollingApi<Device[]>('/api/devices')
  const connectedCount = devices?.filter((device) => device.connected).length ?? 0

  return (
    <MonitoringLayout
      activePage="devices"
      onRefresh={() => void refresh()}
      refreshing={refreshing}
      updatedAt={updatedAt}
    >
      <section className="page-title-row">
        <div>
          <div className="eyebrow"><Router size={14} /> LOCAL NETWORK</div>
          <h1>Device monitor</h1>
          <p>Devices currently visible on the Raspberry Pi network.</p>
        </div>
      </section>

      {error && (
        <div className="error-banner" role="alert">
          <AlertTriangle size={18} />
          <div><strong>Could not load device status</strong><span>{error}</span></div>
          <button type="button" onClick={() => void refresh()}>Try again</button>
        </div>
      )}

      <section className="summary-grid device-summary" aria-label="Device summary">
        <article className="summary-card">
          <div className="summary-icon icon-blue"><Wifi size={18} /></div>
          <div className="summary-copy"><span>CONNECTED DEVICES</span><strong>{loading && !devices ? 'Loading…' : connectedCount}</strong><small>Active network clients</small></div>
        </article>
        <article className="summary-card">
          <div className="summary-icon"><Router size={18} /></div>
          <div className="summary-copy"><span>KNOWN DEVICES</span><strong>{loading && !devices ? 'Loading…' : devices?.length ?? 0}</strong><small>Clients returned by the monitor</small></div>
        </article>
      </section>

      <section className="panel device-panel">
        <div className="panel-heading">
          <span className="panel-heading-icon"><Router size={17} /></span>
          <div><h2>Network devices</h2><p>Connection and address information reported by the host.</p></div>
        </div>
        <div className="table-scroll">
          <table>
            <thead><tr><th>Status</th><th>Device</th><th>IP address</th><th>MAC address</th><th>Signal</th></tr></thead>
            <tbody>
              {devices?.map((device) => (
                <tr key={device.mac}>
                  <td>
                    <span className={`device-status ${device.connected ? 'is-connected' : 'is-disconnected'}`}>
                      {device.connected ? <Wifi size={13} /> : <WifiOff size={13} />}
                      {device.connected ? 'Connected' : 'Disconnected'}
                    </span>
                  </td>
                  <td className="device-name">{device.name || 'Unknown device'}</td>
                  <td>{device.ip || '—'}</td>
                  <td className="interface-cell">{device.mac}</td>
                  <td>{device.signal_dbm === null ? '—' : <span className="signal-value"><Signal size={13} /> {device.signal_dbm} dBm</span>}</td>
                </tr>
              ))}
              {devices?.length === 0 && <tr><td className="empty-row" colSpan={5}>No network devices found.</td></tr>}
              {!devices && <tr><td className="empty-row" colSpan={5}>{loading ? 'Loading devices…' : 'No device data available.'}</td></tr>}
            </tbody>
          </table>
        </div>
      </section>
      <footer className="page-footer"><span><Router size={14} /> Device details depend on the interfaces and lease data available to the host.</span><span>Auto-refresh every 30 seconds</span></footer>
    </MonitoringLayout>
  )
}

export default DevicesPage
