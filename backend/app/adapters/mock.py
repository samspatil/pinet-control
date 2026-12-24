"""Mock monitoring adapter for local development and tests."""

from app.schemas.device import Device
from app.schemas.system import (
    CpuMetrics,
    NetworkInterfaceMetrics,
    ResourceMetrics,
    ServiceMetrics,
    SystemMetrics,
)
from app.schemas.security import FirewallRule, SecurityStatus
from app.schemas.vpn import (
    ConnectivityCheck,
    DnsCheck,
    Endpoint,
    KillSwitchCheck,
    SecurityCheck,
    VpnStatus,
)


class MockDeviceAdapter:
    def list_devices(self) -> list[Device]:
        return [
            Device(
                mac="aa:bb:cc:dd:ee:ff",
                ip="192.168.4.9",
                name="Living Room TV",
                connected=True,
                signal_dbm=-48,
            ),
            Device(
                mac="12:34:56:78:9a:bc",
                ip="192.168.4.12",
                name="Phone",
                connected=True,
                signal_dbm=-63,
            ),
        ]


class MockSystemMonitorAdapter:
    def get_metrics(self) -> SystemMetrics:
        service_names = (
            "wg-quick@protonvpn",
            "dnsmasq",
            "hostapd",
            "avahi-daemon",
            "netfilter-persistent",
        )
        return SystemMetrics(
            cpu=CpuMetrics(utilization_percent=18.5, temperature_c=48.2),
            memory=ResourceMetrics(
                used_bytes=1_073_741_824,
                total_bytes=4_294_967_296,
                usage_percent=25.0,
            ),
            disk=ResourceMetrics(
                used_bytes=16_106_127_360,
                total_bytes=32_212_254_720,
                usage_percent=50.0,
            ),
            uptime_seconds=86_400,
            network_interfaces=[
                NetworkInterfaceMetrics(
                    name="protonvpn",
                    bytes_sent=4_100_000,
                    bytes_received=32_500_000,
                    packets_sent=5_200,
                    packets_received=18_600,
                ),
                NetworkInterfaceMetrics(
                    name="end0",
                    bytes_sent=32_600_000,
                    bytes_received=4_200_000,
                    packets_sent=19_000,
                    packets_received=5_400,
                ),
            ],
            services=[
                ServiceMetrics(
                    name=name,
                    active_state="active",
                    enabled_state="enabled",
                    last_state_change="2026-12-24 00:50:00 CET",
                )
                for name in service_names
            ],
        )


class MockVpnMonitorAdapter:
    def get_status(self) -> VpnStatus:
        verified = SecurityCheck(
            state="configured",
            detail="Mock development status.",
        )
        return VpnStatus(
            connected=True,
            interface="protonvpn",
            interface_exists=True,
            interface_up=True,
            endpoint=Endpoint(ip="185.159.158.234", port=51820),
            latest_handshake="2026-12-24T00:50:00Z",
            handshake_age_seconds=12,
            received_bytes=32_500_000,
            transmitted_bytes=4_100_000,
            tunnel_uptime_seconds=86_400,
            public_ipv4="198.51.100.24",
            dns=DnsCheck(
                configured_resolvers=["10.2.0.1"],
                tested_hostname="example.com",
                resolved=True,
            ),
            connectivity=ConnectivityCheck(
                tested=True,
                connected_through_vpn=True,
                route_uses_vpn_interface=True,
            ),
            kill_switch=KillSwitchCheck(
                rules_configured=True,
                effective_leak_prevention_verified=False,
                detail="Passive rule inspection does not verify leak prevention.",
                hotspot_to_vpn=verified,
                vpn_to_hotspot_established=verified,
                hotspot_to_other_interfaces_blocked=verified,
                vpn_nat=verified,
                dns_redirection=verified,
                ipv4_forwarding=verified,
                ipv6_forwarding_protection=verified,
            ),
        )


class MockSecurityMonitorAdapter:
    def get_status(self) -> SecurityStatus:
        mock_check = SecurityCheck(
            state="configured",
            detail="Mock development status.",
        )
        return SecurityStatus(
            updated_at="2026-12-24T00:50:00Z",
            kill_switch=KillSwitchCheck(
                rules_configured=True,
                effective_leak_prevention_verified=False,
                detail="Passive rule inspection does not verify leak prevention.",
                hotspot_to_vpn=mock_check,
                vpn_to_hotspot_established=mock_check,
                hotspot_to_other_interfaces_blocked=mock_check,
                vpn_nat=mock_check,
                dns_redirection=mock_check,
                ipv4_forwarding=mock_check,
                ipv6_forwarding_protection=mock_check,
            ),
            forwarding_rules=[
                FirewallRule(
                    packets=1420,
                    bytes=184320,
                    target="ACCEPT",
                    protocol="all",
                    input_interface="wlx6c4cbcb998d9",
                    output_interface="protonvpn",
                    source="192.168.4.0/24",
                    destination="0.0.0.0/0",
                ),
                FirewallRule(
                    packets=37,
                    bytes=2960,
                    target="DROP",
                    protocol="all",
                    input_interface="wlx6c4cbcb998d9",
                    output_interface="!protonvpn",
                    source="0.0.0.0/0",
                    destination="0.0.0.0/0",
                ),
            ],
            nat_rules=[
                "-A PREROUTING -i wlx6c4cbcb998d9 -p udp --dport 53 -j REDIRECT --to-ports 53",
                "-A POSTROUTING -o protonvpn -j MASQUERADE",
            ],
            ipv6_forwarding_rules=[
                "-P FORWARD DROP",
                "-A FORWARD -i wlx6c4cbcb998d9 -j DROP",
            ],
            blocked_packets=37,
            blocked_bytes=2960,
        )

