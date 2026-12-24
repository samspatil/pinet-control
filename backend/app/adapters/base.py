"""Interfaces for platform-specific monitoring adapters."""

from typing import Protocol

from app.schemas.device import Device
from app.schemas.system import SystemMetrics
from app.schemas.vpn import VpnStatus


class DeviceAdapter(Protocol):
    def list_devices(self) -> list[Device]:
        """Return devices currently associated with the hotspot."""
        ...


class SystemMonitorAdapter(Protocol):
    def get_metrics(self) -> SystemMetrics:
        """Return current hardware, network, and service metrics."""
        ...


class VpnMonitorAdapter(Protocol):
    def get_status(self) -> VpnStatus:
        """Return VPN connection and read-only network security checks."""
        ...

