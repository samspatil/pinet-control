"""Read-only firewall and security monitoring for Raspberry Pi."""

import subprocess
from datetime import datetime, timezone
from shlex import split

from app.adapters.raspberry_pi_vpn import RaspberryPiVpnMonitorAdapter
from app.schemas.security import FirewallRule, SecurityStatus


PRIVILEGED_READ_COMMANDS = {
    ("iptables", "-nvxL", "FORWARD"),
    ("iptables", "-t", "nat", "-S"),
    ("ip6tables", "-S", "FORWARD"),
}


class RaspberryPiSecurityMonitorAdapter:
    def __init__(
        self,
        vpn_interface: str = "protonvpn",
        hotspot_interface: str = "wlx6c4cbcb998d9",
    ) -> None:
        self.vpn_checker = RaspberryPiVpnMonitorAdapter(
            interface=vpn_interface,
            hotspot_interface=hotspot_interface,
        )

    def get_status(self) -> SecurityStatus:
        forward_counters = self._run(["iptables", "-nvxL", "FORWARD"])
        nat_rules = self._run(["iptables", "-t", "nat", "-S"])
        ipv6_rules = self._run(["ip6tables", "-S", "FORWARD"])
        if forward_counters.ok:
            forwarding_rules, blocked_packets, blocked_bytes = (
                self._parse_forward_rules(forward_counters.output)
            )
        else:
            forwarding_rules, blocked_packets, blocked_bytes = None, None, None

        return SecurityStatus(
            updated_at=datetime.now(timezone.utc),
            kill_switch=self.vpn_checker.get_kill_switch_status(),
            forwarding_rules=forwarding_rules,
            nat_rules=nat_rules.output.splitlines() if nat_rules.ok else None,
            ipv6_forwarding_rules=(
                ipv6_rules.output.splitlines() if ipv6_rules.ok else None
            ),
            blocked_packets=blocked_packets,
            blocked_bytes=blocked_bytes,
        )

    @staticmethod
    def _parse_forward_rules(
        output: str,
    ) -> tuple[list[FirewallRule], int, int]:
        rules: list[FirewallRule] = []
        blocked_packets = 0
        blocked_bytes = 0

        for line in output.splitlines():
            try:
                fields = split(line)
                packets = int(fields[0])
                byte_count = int(fields[1])
            except (ValueError, IndexError):
                continue
            if len(fields) < 9:
                continue

            target = fields[2]
            rules.append(
                FirewallRule(
                    packets=packets,
                    bytes=byte_count,
                    target=target,
                    protocol=fields[3],
                    input_interface=fields[5],
                    output_interface=fields[6],
                    source=fields[7],
                    destination=fields[8],
                )
            )
            if target in {"DROP", "REJECT"}:
                blocked_packets += packets
                blocked_bytes += byte_count

        return rules, blocked_packets, blocked_bytes

    @staticmethod
    def _run(arguments: list[str]) -> "_CommandResult":
        if tuple(arguments) in PRIVILEGED_READ_COMMANDS:
            arguments = ["sudo", "-n", *arguments]
        try:
            result = subprocess.run(
                arguments,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            return _CommandResult(False, "", str(error))
        return _CommandResult(
            result.returncode == 0,
            result.stdout,
            result.stderr.strip() or None,
        )


class _CommandResult:
    def __init__(self, ok: bool, output: str, detail: str | None) -> None:
        self.ok = ok
        self.output = output
        self.detail = detail
