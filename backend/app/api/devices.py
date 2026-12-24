"""Connected-device monitoring API routes."""

from fastapi import APIRouter

from app.schemas.device import Device
from app.services.device_monitor import DeviceMonitorService

router = APIRouter(prefix="/api/devices", tags=["devices"])


def create_device_router(service: DeviceMonitorService) -> APIRouter:
    @router.get("", response_model=list[Device])
    def list_devices() -> list[Device]:
        return service.list_devices()

    return router

