# PiNet Control

PiNet Control is a read-only monitoring dashboard for a Raspberry Pi running
RaspAP and Proton VPN (WireGuard). The backend uses FastAPI and the frontend
uses React, TypeScript, and Vite.

The monitor does not change WireGuard, routing, firewall rules, or hotspot
configuration. Firewall rule inspection reports what is configured; it does
not prove that traffic cannot leak outside the VPN.

## Current features

- `GET /api/devices` — connected hotspot clients
- `GET /api/system` — CPU, temperature, memory, disk, uptime, interfaces, and
  service state
- `GET /api/vpn/status` — WireGuard status, handshake, transfer totals, DNS and
  VPN connectivity checks
- `GET /api/security/status` — forwarding and NAT rules, IPv6 forwarding rules,
  kill-switch configuration indicators, and DROP/REJECT packet counters
- `/` — monitoring overview
- `/devices` — connected device dashboard
- `/system` — hardware, network interface, and service dashboard
- `/vpn` — WireGuard tunnel and network checks dashboard
- `/security` — Firewall & Security dashboard

The security endpoint performs passive, read-only checks. It reports whether
expected settings/rules were found and does not label the host leak-free.
Production checks may return `unknown` when the required system commands or
firewall state are unavailable to the application user.

## Development setup

### Backend

From the repository root, create and activate a virtual environment, then
install the backend dependencies:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the API in development mode (mock monitoring data is used by default):

```powershell
$env:APP_ENVIRONMENT = "development"
python -m uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive API documentation
is at `http://127.0.0.1:8000/docs`.

### Frontend

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal. The overview and monitor pages are
available at `/`, `/devices`, `/system`, `/vpn`, and `/security`. The
development server proxies `/api` requests to `http://127.0.0.1:8000`.

## Production mode

On the Raspberry Pi, install the backend dependencies in a virtual environment
and set `APP_ENVIRONMENT=production` in the backend process environment. The
backend then reads live host state using tools such as `wg`, `ip`, `systemctl`,
`iptables`, `ip6tables`, `sysctl`, and `getent`.

The production monitor expects the WireGuard interface `protonvpn` and hotspot
interface `wlx6c4cbcb998d9`. Some checks can be unavailable if the service
account cannot read the relevant operating-system state. Do not run the whole
web application as root to work around permission errors; investigate the
specific read permission needed instead.

On Raspberry Pi OS, the API service account may not be allowed to read
WireGuard peer telemetry or firewall rules. The backend uses non-interactive
`sudo` only for fixed, read-only WireGuard and firewall queries. Grant those
exact commands, not the entire utilities:

```bash
command -v wg iptables-save ip6tables-save iptables ip6tables
sudo visudo -f /etc/sudoers.d/pinet-control-wg
```

Add the following entries, replacing each command path if `command -v` returned
a different path:

```text
Cmnd_Alias PINET_WG_READ = \
    /usr/bin/wg show protonvpn endpoints, \
    /usr/bin/wg show protonvpn latest-handshakes, \
    /usr/bin/wg show protonvpn transfer
Cmnd_Alias PINET_FIREWALL_READ = \
    /usr/sbin/iptables-save, \
    /usr/sbin/iptables-save -t nat, \
    /usr/sbin/ip6tables-save, \
    /usr/sbin/iptables -nvxL FORWARD, \
    /usr/sbin/iptables -t nat -S, \
    /usr/sbin/ip6tables -S FORWARD
pinet-monitor ALL=(root) NOPASSWD: PINET_WG_READ, PINET_FIREWALL_READ
```

Validate the file and test as the service account:

```bash
sudo chown root:root /etc/sudoers.d/pinet-control-wg
sudo chmod 0440 /etc/sudoers.d/pinet-control-wg
sudo visudo -c
sudo -u pinet-monitor sudo -n wg show protonvpn latest-handshakes
sudo -u pinet-monitor sudo -n /usr/sbin/iptables-save -t nat
sudo systemctl restart pinet-control
```

The checks report configuration state only; even configured firewall rules do
not prove that traffic cannot leak outside the VPN.

Build the frontend assets with:

```powershell
cd frontend
npm run build
```

Production Nginx/systemd deployment and authentication still need to be
configured before exposing the dashboard beyond a trusted development setup.

## Tests and checks

Backend tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Frontend lint and production build:

```powershell
cd frontend
npm run lint
npm run build
```