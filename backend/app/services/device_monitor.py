"""Hotspot device monitoring service."""

from app.adapters.base import DeviceAdapter
from app.schemas.device import Device


class DeviceMonitorService:
    def __init__(self, adapter: DeviceAdapter) -> None:
        self.adapter = adapter

    def list_devices(self) -> list[Device]:
        return self.adapter.list_devices()
