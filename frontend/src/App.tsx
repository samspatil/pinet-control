import DevicesPage from './pages/DevicesPage'
import FirewallSecurityPage from './pages/FirewallSecurityPage'
import OverviewPage from './pages/OverviewPage'
import SystemPage from './pages/SystemPage'
import VpnPage from './pages/VpnPage'
import './App.css'

function App() {
  const path = window.location.pathname.replace(/\/+$/, '') || '/'

  switch (path) {
    case '/devices':
      return <DevicesPage />
    case '/system':
      return <SystemPage />
    case '/vpn':
      return <VpnPage />
    case '/security':
      return <FirewallSecurityPage />
    case '/':
      return <OverviewPage />
    default:
      return <OverviewPage />
  }
}

export default App
