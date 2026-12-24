from unittest.mock import Mock

from fastapi.testclient import TestClient

from app.adapters.raspberry_pi import RaspberryPiSystemMonitorAdapter
from app.main import app


def test_system_metrics_endpoint_returns_mock_hardware_and_service_data() -> None:
    response = TestClient(app).get("/api/system")

    assert response.status_code == 200
    metrics = response.json()
    assert metrics["cpu"]["utilization_percent"] == 18.5
    assert metrics["cpu"]["temperature_c"] == 48.2
    assert metrics["memory"]["total_bytes"] > 0
    assert metrics["disk"]["total_bytes"] > 0
    assert metrics["uptime_seconds"] > 0
    assert {item["name"] for item in metrics["network_interfaces"]} == {
        "protonvpn",
        "end0",
    }
    services = {item["name"]: item for item in metrics["services"]}
    assert set(services) == {
        "wg-quick@protonvpn",
        "dnsmasq",
        "hostapd",
        "avahi-daemon",
        "netfilter-persistent",
    }
    for service in services.values():
        assert service["active_state"] == "active"
        assert service["enabled_state"] == "enabled"
        assert service["last_state_change"] is not None


def test_systemd_service_status_exposes_active_enabled_and_change_time(
    monkeypatch,
) -> None:
    class Result:
        returncode = 0
        stdout = (
            "LoadState=loaded\n"
            "ActiveState=active\n"
            "UnitFileState=enabled\n"
            "StateChangeTimestamp=Thu 2026-12-24 00:50:00 CET\n"
        )

    monkeypatch.setattr(
        "app.adapters.raspberry_pi.subprocess.run",
        Mock(return_value=Result()),
    )

    service = RaspberryPiSystemMonitorAdapter._get_service_status("dnsmasq")

    assert service.active_state == "active"
    assert service.enabled_state == "enabled"
    assert service.last_state_change == "Thu 2026-12-24 00:50:00 CET"


def test_systemd_service_status_uses_none_when_change_time_is_unavailable(
    monkeypatch,
) -> None:
    class Result:
        returncode = 0
        stdout = (
            "LoadState=loaded\n"
            "ActiveState=inactive\n"
            "UnitFileState=disabled\n"
            "StateChangeTimestamp=n/a\n"
        )

    monkeypatch.setattr(
        "app.adapters.raspberry_pi.subprocess.run",
        Mock(return_value=Result()),
    )

    service = RaspberryPiSystemMonitorAdapter._get_service_status("hostapd")

    assert service.active_state == "inactive"
    assert service.enabled_state == "disabled"
    assert service.last_state_change is None
