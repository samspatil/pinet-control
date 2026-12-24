"""Raspberry Pi monitoring adapter."""

import subprocess
from dataclasses import dataclass
from pathlib import Path
from time import time

import psutil

from app.schemas.device import Device
from app.schemas.system import (
    CpuMetrics,
    NetworkInterfaceMetrics,
    ResourceMetrics,
    ServiceMetrics,
    SystemMetrics,
)


@dataclass(frozen=True)
class Lease:
    ip: str
    hostname: str


class RaspberryPiDeviceAdapter:
    def __init__(
        self,
        interface: str = "wlx6c4cbcb998d9",
        lease_file: str = "/var/lib/misc/dnsmasq.leases",
    ) -> None:
        self.interface = interface
        self.lease_file = Path(lease_file)

    def list_devices(self) -> list[Device]:
        associated = self._read_associated_devices()
        leases = self._read_dnsmasq_leases()

        devices: list[Device] = []
        for mac, signal_dbm in associated.items():
            lease = leases.get(mac)
            devices.append(
                Device(
                    mac=mac,
                    ip=lease.ip if lease else None,
                    name=lease.hostname if lease and lease.hostname != "*" else None,
                    connected=True,
                    signal_dbm=signal_dbm,
                )
            )

        return sorted(devices, key=lambda device: device.mac)

    def _read_associated_devices(self) -> dict[str, int | None]:
        try:
            result = subprocess.run(
                ["iw", "dev", self.interface, "station", "dump"],
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
        except (FileNotFoundError, subprocess.SubprocessError):
            return {}

        devices: dict[str, int | None] = {}
        mac: str | None = None
        signal_dbm: int | None = None

        for line in result.stdout.splitlines():
            stripped = line.strip()
            if stripped.startswith("Station "):
                if mac:
                    devices[mac] = signal_dbm
                mac = stripped.removeprefix("Station ").split()[0].lower()
                signal_dbm = None
            elif mac and stripped.startswith("signal:"):
                try:
                    signal_dbm = int(stripped.split()[1])
                except (IndexError, ValueError):
                    signal_dbm = None

        if mac:
            devices[mac] = signal_dbm
        return devices

    def _read_dnsmasq_leases(self) -> dict[str, Lease]:
        leases: dict[str, Lease] = {}
        try:
            lines = self.lease_file.read_text(encoding="utf-8").splitlines()
        except (FileNotFoundError, PermissionError, OSError):
            return leases

        for line in lines:
            parts = line.split()
            if len(parts) < 5:
                continue
            _, mac, ip, hostname, _ = parts[:5]
            leases[mac.lower()] = Lease(ip=ip, hostname=hostname)
        return leases


class RaspberryPiSystemMonitorAdapter:
    SERVICE_UNITS = (
        "wg-quick@protonvpn",
        "dnsmasq",
        "hostapd",
        "avahi-daemon",
        "netfilter-persistent",
    )

    def __init__(
        self,
        filesystem: str = "/",
        temperature_file: str = "/sys/class/thermal/thermal_zone0/temp",
    ) -> None:
        self.filesystem = filesystem
        self.temperature_file = Path(temperature_file)

    def get_metrics(self) -> SystemMetrics:
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage(self.filesystem)
        network = psutil.net_io_counters(pernic=True)
        boot_time = psutil.boot_time()

        interfaces = [
            NetworkInterfaceMetrics(
                name=name,
                bytes_sent=stats.bytes_sent,
                bytes_received=stats.bytes_recv,
                packets_sent=stats.packets_sent,
                packets_received=stats.packets_recv,
            )
            for name, stats in sorted(network.items())
        ]

        return SystemMetrics(
            cpu=CpuMetrics(
                utilization_percent=psutil.cpu_percent(interval=0.1),
                temperature_c=self._read_cpu_temperature(),
            ),
            memory=ResourceMetrics(
                used_bytes=memory.used,
                total_bytes=memory.total,
                usage_percent=memory.percent,
            ),
            disk=ResourceMetrics(
                used_bytes=disk.used,
                total_bytes=disk.total,
                usage_percent=disk.percent,
            ),
            uptime_seconds=max(0, int(time() - boot_time)),
            network_interfaces=interfaces,
            services=[self._get_service_status(unit) for unit in self.SERVICE_UNITS],
        )

    def _read_cpu_temperature(self) -> float | None:
        try:
            return int(self.temperature_file.read_text(encoding="utf-8").strip()) / 1000
        except (FileNotFoundError, PermissionError, OSError, ValueError):
            return None

    @staticmethod
    def _get_service_status(unit: str) -> ServiceMetrics:
        try:
            result = subprocess.run(
                [
                    "systemctl",
                    "show",
                    "--no-pager",
                    "--property=LoadState",
                    "--property=ActiveState",
                    "--property=UnitFileState",
                    "--property=StateChangeTimestamp",
                    unit,
                ],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return ServiceMetrics(
                name=unit,
                active_state="unknown",
                enabled_state="unknown",
                detail="systemctl is unavailable or timed out",
            )

        properties = {}
        for line in result.stdout.splitlines():
            key, separator, value = line.partition("=")
            if separator:
                properties[key] = value

        if properties.get("LoadState") == "not-found":
            return ServiceMetrics(
                name=unit,
                active_state="not-found",
                enabled_state="not-found",
            )

        active_state = properties.get("ActiveState")
        allowed_active_states = {
            "active",
            "inactive",
            "activating",
            "deactivating",
            "reloading",
            "maintenance",
            "refreshing",
            "failed",
        }
        if active_state not in allowed_active_states:
            active_state = "unknown"

        enabled_state = properties.get("UnitFileState") or "unknown"
        last_state_change = properties.get("StateChangeTimestamp")
        if last_state_change in {"", "n/a"}:
            last_state_change = None

        if active_state != "unknown":
            return ServiceMetrics(
                name=unit,
                active_state=active_state,
                enabled_state=enabled_state,
                last_state_change=last_state_change,
            )

        return ServiceMetrics(
            name=unit,
            active_state="unknown",
            enabled_state=enabled_state,
            last_state_change=last_state_change,
            detail="systemctl did not return a service state",
        )

