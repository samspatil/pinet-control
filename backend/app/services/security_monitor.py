"""Firewall and security monitoring service."""

from typing import Protocol

from app.schemas.security import SecurityStatus


class SecurityMonitorAdapter(Protocol):
    def get_status(self) -> SecurityStatus:
        """Return the current read-only firewall status."""
        ...


class SecurityMonitorService:
    def __init__(self, adapter: SecurityMonitorAdapter) -> None:
        self.adapter = adapter

    def get_status(self) -> SecurityStatus:
        return self.adapter.get_status()
