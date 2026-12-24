"""Firewall and security API routes."""

from fastapi import APIRouter

from app.schemas.security import SecurityStatus
from app.services.security_monitor import SecurityMonitorService


def create_security_router(service: SecurityMonitorService) -> APIRouter:
    router = APIRouter(prefix="/api/security", tags=["security"])

    @router.get("/status", response_model=SecurityStatus)
    def get_security_status() -> SecurityStatus:
        return service.get_status()

    return router
