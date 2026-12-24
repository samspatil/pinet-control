from unittest.mock import Mock

from fastapi.testclient import TestClient

from app.adapters.raspberry_pi_vpn import RaspberryPiVpnMonitorAdapter
from app.main import app


def test_vpn_status_endpoint_returns_mock_connection_and_checks() -> None:
    response = TestClient(app).get("/api/vpn/status")

    assert response.status_code == 200
    status = response.json()
    assert status["connected"] is True
    assert status["interface"] == "protonvpn"
    assert status["endpoint"] == {
        "ip": "185.159.158.234",
        "port": 51820,
    }
    assert status["public_ipv4"] == "198.51.100.24"
    assert status["connectivity"]["connected_through_vpn"] is True
    assert status["kill_switch"]["rules_configured"] is True
    assert status["kill_switch"]["effective_leak_prevention_verified"] is False


def test_wireguard_output_parsers() -> None:
    assert RaspberryPiVpnMonitorAdapter._parse_endpoint(
        "peer-key 185.159.158.234:51820\n"
    ).model_dump() == {"ip": "185.159.158.234", "port": 51820}
    assert RaspberryPiVpnMonitorAdapter._latest_handshake(
        "peer-a 100\npeer-b 200\n"
    ) == 200
    assert RaspberryPiVpnMonitorAdapter._parse_transfer(
        "peer-a 1000 2000\npeer-b 30 40\n"
    ) == (1030, 2040)


def test_privileged_read_queries_use_noninteractive_sudo(monkeypatch) -> None:
    runner = Mock(return_value=Mock(returncode=0, stdout="", stderr=""))
    monkeypatch.setattr("app.adapters.raspberry_pi_vpn.subprocess.run", runner)

    RaspberryPiVpnMonitorAdapter._run(["wg", "show", "protonvpn", "latest-handshakes"])
    RaspberryPiVpnMonitorAdapter._run(["iptables-save"])
    RaspberryPiVpnMonitorAdapter._run(["iptables-save", "-t", "nat"])
    RaspberryPiVpnMonitorAdapter._run(["ip6tables-save"])
    RaspberryPiVpnMonitorAdapter._run(["ip", "-4", "route", "get", "1.1.1.1"])

    assert runner.call_args_list[0].args[0] == [
        "sudo",
        "-n",
        "wg",
        "show",
        "protonvpn",
        "latest-handshakes",
    ]
    assert runner.call_args_list[1].args[0] == [
        "sudo",
        "-n",
        "iptables-save",
    ]
    assert runner.call_args_list[2].args[0] == [
        "sudo",
        "-n",
        "iptables-save",
        "-t",
        "nat",
    ]
    assert runner.call_args_list[3].args[0] == [
        "sudo",
        "-n",
        "ip6tables-save",
    ]
    assert runner.call_args_list[4].args[0] == [
        "ip",
        "-4",
        "route",
        "get",
        "1.1.1.1",
    ]


def test_tunnel_uptime_is_unknown_if_systemd_unit_not_active() -> None:
    assert RaspberryPiVpnMonitorAdapter._get_tunnel_uptime(
        {"ActiveState": "inactive", "ActiveEnterTimestampMonotonic": "100"}
    ) is None


def test_kill_switch_does_not_claim_verification_without_readable_rules(
    monkeypatch,
) -> None:
    class FailedResult:
        returncode = 1
        stdout = ""
        stderr = "permission denied"

    monkeypatch.setattr(
        "app.adapters.raspberry_pi_vpn.subprocess.run",
        Mock(return_value=FailedResult()),
    )
    adapter = RaspberryPiVpnMonitorAdapter()

    result = adapter._verify_kill_switch()

    assert result.rules_configured is None
    assert result.hotspot_to_vpn.state == "unknown"
    assert result.ipv6_forwarding_protection.state == "unknown"


def test_dns_redirection_match_requires_a_single_rule() -> None:
    adapter = RaspberryPiVpnMonitorAdapter()

    assert adapter._has_dns_redirect_rule(
        "-A PREROUTING -i wlx6c4cbcb998d9 -p udp --dport 53 -j ACCEPT\n"
        "-A OUTPUT -j REDIRECT --to-ports 53\n"
    ) is False
    assert adapter._has_dns_redirect_rule(
        "-A PREROUTING -i wlx6c4cbcb998d9 -p udp --dport 53 "
        "-j REDIRECT --to-ports 53\n"
    ) is True


def test_hotspot_block_rule_must_precede_broad_accept_rules() -> None:
    adapter = RaspberryPiVpnMonitorAdapter()

    assert adapter._has_block_other_interfaces_rule(
        "-A FORWARD -i wlx6c4cbcb998d9 -o protonvpn -j ACCEPT\n"
        "-A FORWARD -i wlx6c4cbcb998d9 ! -o protonvpn -j DROP\n"
    ) is True
    assert adapter._has_block_other_interfaces_rule(
        "-A FORWARD -i wlx6c4cbcb998d9 -j ACCEPT\n"
        "-A FORWARD -i wlx6c4cbcb998d9 ! -o protonvpn -j DROP\n"
    ) is False
