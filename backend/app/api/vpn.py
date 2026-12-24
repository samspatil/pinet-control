"""VPN monitoring API routes."""

from fastapi import APIRouter

from app.schemas.vpn import VpnStatus
from app.services.vpn_monitor import VpnMonitorService


def create_vpn_router(service: VpnMonitorService) -> APIRouter:
    router = APIRouter(prefix="/api/vpn", tags=["vpn"])

    @router.get("/status", response_model=VpnStatus)
    def get_vpn_status() -> VpnStatus:
        return service.get_status()

    return router

