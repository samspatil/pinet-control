from fastapi.testclient import TestClient

from app.adapters.raspberry_pi_security import RaspberryPiSecurityMonitorAdapter
from app.main import app


def test_security_status_route_returns_firewall_snapshot() -> None:
    response = TestClient(app).get("/api/security/status")

    assert response.status_code == 200
    status = response.json()
    assert status["kill_switch"]["rules_configured"] is True
    assert status["kill_switch"]["effective_leak_prevention_verified"] is False
    assert status["blocked_packets"] == 37
    assert len(status["forwarding_rules"]) == 2
    assert len(status["nat_rules"]) == 2
    assert status["ipv6_forwarding_rules"]


def test_forwarding_counters_sum_drop_and_reject_only() -> None:
    rules, blocked_packets, blocked_bytes = (
        RaspberryPiSecurityMonitorAdapter._parse_forward_rules(
            "Chain FORWARD (policy ACCEPT 0 packets, 0 bytes)\n"
            " pkts bytes target prot opt in out source destination\n"
            "   12  1200 ACCEPT all -- wlan0 protonvpn 0.0.0.0/0 0.0.0.0/0\n"
            "    3   300 DROP   all -- wlan0 !protonvpn 0.0.0.0/0 0.0.0.0/0\n"
            "    4   400 REJECT all -- wlan0 !protonvpn 0.0.0.0/0 0.0.0.0/0\n"
        )
    )

    assert len(rules) == 3
    assert blocked_packets == 7
    assert blocked_bytes == 700
