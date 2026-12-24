"""System metrics collection service."""

from app.adapters.base import SystemMonitorAdapter
from app.schemas.system import SystemMetrics


class SystemMonitorService:
    def __init__(self, adapter: SystemMonitorAdapter) -> None:
        self.adapter = adapter

    def get_metrics(self) -> SystemMetrics:
        return self.adapter.get_metrics()

