import { ArrowRight, Shield, ShieldCheck } from 'lucide-react'
import FirewallSecurityPage from './pages/FirewallSecurityPage'
import './App.css'

function App() {
  if (window.location.pathname === '/security') {
    return <FirewallSecurityPage />
  }

  return (
    <main className="landing-page">
      <a className="brand" href="/">
        <span className="brand-mark"><Shield size={20} /></span>
        <span><strong>PiNet</strong><small>CONTROL CENTER</small></span>
      </a>
      <div className="landing-content">
        <div className="landing-icon"><ShieldCheck size={26} /></div>
        <div className="eyebrow">PINET CONTROL</div>
        <h1>Network overview</h1>
        <p>Monitor your Raspberry Pi network and review its protection status.</p>
        <a className="primary-link" href="/security">
          Open Firewall &amp; Security <ArrowRight size={16} />
        </a>
      </div>
    </main>
  )
}

export default App
