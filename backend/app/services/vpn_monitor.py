"""WireGuard VPN monitoring service."""

from app.adapters.base import VpnMonitorAdapter
from app.schemas.vpn import VpnStatus


class VpnMonitorService:
    def __init__(self, adapter: VpnMonitorAdapter) -> None:
        self.adapter = adapter

    def get_status(self) -> VpnStatus:
        return self.adapter.get_status()

