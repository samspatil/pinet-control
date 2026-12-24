from fastapi.testclient import TestClient

from app.adapters.mock import MockDeviceAdapter
from app.api.devices import create_device_router
from app.main import app
from app.services.device_monitor import DeviceMonitorService


def test_mock_devices_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/api/devices")

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["mac"] == "aa:bb:cc:dd:ee:ff"


def test_device_service_returns_adapter_devices() -> None:
    service = DeviceMonitorService(MockDeviceAdapter())

    devices = service.list_devices()

    assert devices
    assert devices[0].connected is True
