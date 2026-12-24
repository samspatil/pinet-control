from fastapi import FastAPI

from app.adapters.mock import (
    MockDeviceAdapter,
    MockSecurityMonitorAdapter,
    MockSystemMonitorAdapter,
    MockVpnMonitorAdapter,
)
from app.adapters.raspberry_pi import (
    RaspberryPiDeviceAdapter,
    RaspberryPiSystemMonitorAdapter,
)
from app.adapters.raspberry_pi_security import RaspberryPiSecurityMonitorAdapter
from app.adapters.raspberry_pi_vpn import RaspberryPiVpnMonitorAdapter
from app.api.devices import create_device_router
from app.api.security import create_security_router
from app.api.system import create_system_router
from app.api.vpn import create_vpn_router
from app.core.config import is_production
from app.services.device_monitor import DeviceMonitorService
from app.services.security_monitor import SecurityMonitorService
from app.services.system_monitor import SystemMonitorService
from app.services.vpn_monitor import VpnMonitorService

app = FastAPI(title="PiNet Control")

device_adapter = (
    RaspberryPiDeviceAdapter()
    if is_production()
    else MockDeviceAdapter()
)
device_service = DeviceMonitorService(device_adapter)
app.include_router(create_device_router(device_service))

system_adapter = (
    RaspberryPiSystemMonitorAdapter()
    if is_production()
    else MockSystemMonitorAdapter()
)
system_service = SystemMonitorService(system_adapter)
app.include_router(create_system_router(system_service))

vpn_adapter = (
    RaspberryPiVpnMonitorAdapter()
    if is_production()
    else MockVpnMonitorAdapter()
)
vpn_service = VpnMonitorService(vpn_adapter)
app.include_router(create_vpn_router(vpn_service))

security_adapter = (
    RaspberryPiSecurityMonitorAdapter()
    if is_production()
    else MockSecurityMonitorAdapter()
)
security_service = SecurityMonitorService(security_adapter)
app.include_router(create_security_router(security_service))