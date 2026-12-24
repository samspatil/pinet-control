from typing import Literal

from pydantic import BaseModel


class CpuMetrics(BaseModel):
    utilization_percent: float
    temperature_c: float | None


class ResourceMetrics(BaseModel):
    used_bytes: int
    total_bytes: int
    usage_percent: float


class NetworkInterfaceMetrics(BaseModel):
    name: str
    bytes_sent: int
    bytes_received: int
    packets_sent: int
    packets_received: int


class ServiceMetrics(BaseModel):
    name: str
    active_state: Literal[
        "active",
        "inactive",
        "activating",
        "deactivating",
        "reloading",
        "maintenance",
        "refreshing",
        "failed",
        "not-found",
        "unknown",
    ]
    enabled_state: str
    last_state_change: str | None = None
    detail: str | None = None


class SystemMetrics(BaseModel):
    cpu: CpuMetrics
    memory: ResourceMetrics
    disk: ResourceMetrics
    uptime_seconds: int
    network_interfaces: list[NetworkInterfaceMetrics]
    services: list[ServiceMetrics]
