"""System metrics API routes."""

from fastapi import APIRouter

from app.schemas.system import SystemMetrics
from app.services.system_monitor import SystemMonitorService


def create_system_router(service: SystemMonitorService) -> APIRouter:
    router = APIRouter(prefix="/api/system", tags=["system"])

    @router.get("", response_model=SystemMetrics)
    def get_system_metrics() -> SystemMetrics:
        return service.get_metrics()

    return router