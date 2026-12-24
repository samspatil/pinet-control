"""Read-only Raspberry Pi VPN and network security monitoring."""

import ipaddress
import re
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from shlex import split

from app.schemas.vpn import (
    ConnectivityCheck,
    DnsCheck,
    Endpoint,
    KillSwitchCheck,
    SecurityCheck,
    VpnStatus,
)

PRIVILEGED_READ_COMMANDS = {
    ("wg", "show", "protonvpn", "endpoints"),
    ("wg", "show", "protonvpn", "latest-handshakes"),
    ("wg", "show", "protonvpn", "transfer"),
    ("iptables-save",),
    ("iptables-save", "-t", "nat"),
    ("ip6tables-save",),
}


class RaspberryPiVpnMonitorAdapter:
    PUBLIC_IP_URL = "https://api.ipify.org"
    PUBLIC_IP_HOSTNAME = "api.ipify.org"
    DNS_TEST_HOSTNAME = "example.com"

    def __init__(
        self,
        interface: str = "protonvpn",
        hotspot_interface: str = "wlx6c4cbcb998d9",
        resolv_conf: str = "/etc/resolv.conf",
    ) -> None:
        self.interface = interface
        self.hotspot_interface = hotspot_interface
        self.resolv_conf = Path(resolv_conf)

    def get_status(self) -> VpnStatus:
        interface_exists, interface_up = self._get_interface_state()
        endpoints = self._run(["wg", "show", self.interface, "endpoints"])
        handshakes = self._run(
            ["wg", "show", self.interface, "latest-handshakes"]
        )
        transfers = self._run(["wg", "show", self.interface, "transfer"])
        endpoint = self._parse_endpoint(endpoints.output) if endpoints.ok else None
        handshake_epoch = self._latest_handshake(handshakes.output) if handshakes.ok else None
        handshake_age = (
            max(0, int(time.time()) - handshake_epoch)
            if handshake_epoch
            else None
        )
        received, transmitted = self._parse_transfer(transfers.output) if transfers.ok else (0, 0)
        public_ip_target = self._resolve_hostname(self.PUBLIC_IP_HOSTNAME)
        route_uses_interface = self._route_uses_vpn(public_ip_target)
        public_ipv4 = self._get_public_ipv4()
        dns = self._check_dns()
        unit_properties = self._get_tunnel_unit_properties()
        tunnel_uptime = self._get_tunnel_uptime(unit_properties)

        handshake_recent = handshake_age is not None and handshake_age <= 180
        connected = interface_up is True and handshake_recent
        connectivity = ConnectivityCheck(
            tested=public_ipv4 is not None,
            connected_through_vpn=(
                public_ipv4 is not None and route_uses_interface is True
                if route_uses_interface is not None
                else None
            ),
            route_uses_vpn_interface=route_uses_interface,
            detail=(
                None
                if public_ipv4 and route_uses_interface is True
                else "VPN internet connectivity could not be verified."
            ),
        )

        return VpnStatus(
            connected=connected,
            interface=self.interface,
            interface_exists=interface_exists,
            interface_up=interface_up,
            endpoint=endpoint,
            latest_handshake=(
                datetime.fromtimestamp(handshake_epoch, timezone.utc)
                if handshake_epoch
                else None
            ),
            handshake_age_seconds=handshake_age,
            received_bytes=received,
            transmitted_bytes=transmitted,
            tunnel_uptime_seconds=tunnel_uptime,
            public_ipv4=public_ipv4,
            dns=dns,
            connectivity=connectivity,
            kill_switch=self.get_kill_switch_status(),
        )

    def get_kill_switch_status(self) -> KillSwitchCheck:
        return self._verify_kill_switch()

    def _get_interface_state(self) -> tuple[bool | None, bool | None]:
        result = self._run(["ip", "-j", "link", "show", "dev", self.interface])
        if not result.ok:
            if result.returncode is None:
                return None, None
            return False, False
        return True, '"UP"' in result.output

    def _resolve_hostname(self, hostname: str) -> str | None:
        result = self._run(["getent", "ahostsv4", hostname])
        if not result.ok:
            return None
        for line in result.output.splitlines():
            fields = line.split()
            if not fields:
                continue
            try:
                address = ipaddress.ip_address(fields[0])
            except ValueError:
                continue
            if address.version == 4:
                return str(address)
        return None

    def _route_uses_vpn(self, destination: str | None) -> bool | None:
        if destination is None:
            return None
        result = self._run(["ip", "-4", "route", "get", destination])
        if not result.ok:
            return None
        match = re.search(r"(?:^|\s)dev\s+(\S+)", result.output)
        if not match:
            return False
        return match.group(1) == self.interface

    def _get_public_ipv4(self) -> str | None:
        try:
            with urllib.request.urlopen(self.PUBLIC_IP_URL, timeout=4) as response:
                address = response.read(64).decode("ascii").strip()
            parsed = ipaddress.ip_address(address)
        except (OSError, UnicodeDecodeError, ValueError, urllib.error.URLError):
            return None
        return address if parsed.version == 4 else None

    def _check_dns(self) -> DnsCheck:
        try:
            lines = self.resolv_conf.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            lines = []
        resolvers = [
            parts[1]
            for line in lines
            if len(parts := line.split()) >= 2 and parts[0] == "nameserver"
        ]
        result = self._run(["getent", "ahostsv4", self.DNS_TEST_HOSTNAME])
        if not result.ok:
            return DnsCheck(
                configured_resolvers=resolvers,
                tested_hostname=self.DNS_TEST_HOSTNAME,
                resolved=False if result.returncode is not None else None,
                detail=result.detail or "DNS lookup failed.",
            )
        return DnsCheck(
            configured_resolvers=resolvers,
            tested_hostname=self.DNS_TEST_HOSTNAME,
            resolved=bool(result.output.strip()),
            detail=None if result.output.strip() else "DNS returned no addresses.",
        )

    def _verify_kill_switch(self) -> KillSwitchCheck:
        ipv4_rules = self._run(["iptables-save"])
        nat_rules = self._run(["iptables-save", "-t", "nat"])
        ipv6_rules = self._run(["ip6tables-save"])
        forwarding = self._run(["sysctl", "-n", "net.ipv4.ip_forward"])
        ipv6_forwarding_values = [
            self._run(["sysctl", "-n", f"net.ipv6.conf.{scope}.forwarding"])
            for scope in ("all", "default", self.hotspot_interface)
        ]

        filter_text = ipv4_rules.output if ipv4_rules.ok else ""
        nat_text = nat_rules.output if nat_rules.ok else ""
        ipv6_text = ipv6_rules.output if ipv6_rules.ok else ""

        hotspot_to_vpn = self._rule_check(
            ipv4_rules.ok,
            self._has_rule(
                filter_text,
                ("-i", self.hotspot_interface, "-o", self.interface),
                ("-j", "ACCEPT"),
                chain="FORWARD",
            ),
            "No explicit hotspot-to-VPN forwarding ACCEPT rule was found.",
        )
        vpn_to_hotspot = self._rule_check(
            ipv4_rules.ok,
            any(
                self._has_rule(
                    filter_text,
                    ("-i", self.interface, "-o", self.hotspot_interface),
                    ("-j", "ACCEPT"),
                    state_match,
                    chain="FORWARD",
                )
                for state_match in (
                    ("--ctstate", "RELATED,ESTABLISHED"),
                    ("--state", "RELATED,ESTABLISHED"),
                )
            ),
            "No established/related VPN-to-hotspot forwarding rule was found.",
        )
        hotspot_block = self._rule_check(
            ipv4_rules.ok,
            self._has_block_other_interfaces_rule(filter_text),
            "No explicit hotspot rule blocking egress outside the VPN was found.",
        )
        vpn_nat = self._rule_check(
            nat_rules.ok,
            self._has_rule(
                nat_text,
                ("-o", self.interface),
                ("-j", "MASQUERADE"),
                chain="POSTROUTING",
            ),
            "No VPN-interface MASQUERADE rule was found.",
        )
        dns_redirect = self._rule_check(
            nat_rules.ok,
            self._has_dns_redirect_rule(nat_text),
            "No hotspot DNS redirect rule was found.",
        )
        ipv4_forward = self._rule_check(
            forwarding.ok,
            forwarding.output.strip() == "1",
            "IPv4 forwarding is not enabled or could not be read.",
        )
        ipv6_protection = self._verify_ipv6_protection(
            ipv6_rules.ok,
            ipv6_text,
            all(result.ok for result in ipv6_forwarding_values),
            [result.output.strip() for result in ipv6_forwarding_values],
        )

        checks = (
            hotspot_to_vpn,
            vpn_to_hotspot,
            hotspot_block,
            vpn_nat,
            dns_redirect,
            ipv4_forward,
            ipv6_protection,
        )
        states = [check.state for check in checks]
        return KillSwitchCheck(
            rules_configured=(
                None
                if "unknown" in states
                else all(state == "configured" for state in states)
            ),
            effective_leak_prevention_verified=False,
            detail=(
                "Passive rule inspection checks configuration only; "
                "it does not verify leak prevention."
            ),
            hotspot_to_vpn=hotspot_to_vpn,
            vpn_to_hotspot_established=vpn_to_hotspot,
            hotspot_to_other_interfaces_blocked=hotspot_block,
            vpn_nat=vpn_nat,
            dns_redirection=dns_redirect,
            ipv4_forwarding=ipv4_forward,
            ipv6_forwarding_protection=ipv6_protection,
        )

    def _verify_ipv6_protection(
        self,
        rules_available: bool,
        rules: str,
        forwarding_available: bool,
        forwarding_values: list[str],
    ) -> SecurityCheck:
        if forwarding_available and all(value == "0" for value in forwarding_values):
            return SecurityCheck(
                state="configured",
                detail="IPv6 forwarding is disabled.",
            )
        if not rules_available:
            return SecurityCheck(
                state="unknown",
                detail="IPv6 firewall rules could not be read.",
            )
        blocked = self._has_rule(
            rules,
            ("-i", self.hotspot_interface),
            ("-j", "DROP"),
            chain="FORWARD",
        ) or self._has_rule(
            rules,
            ("-i", self.hotspot_interface),
            ("-j", "REJECT"),
            chain="FORWARD",
        )
        return SecurityCheck(
            state="configured" if blocked else "not_configured",
            detail=(
                "An IPv6 hotspot forwarding block was found."
                if blocked
                else "IPv6 forwarding protection could not be confirmed."
            ),
        )

    @staticmethod
    def _rule_check(
        rules_available: bool,
        matched: bool,
        failure_detail: str,
    ) -> SecurityCheck:
        if not rules_available:
            return SecurityCheck(
                state="unknown",
                detail="Required system rules or settings could not be read.",
            )
        return SecurityCheck(
            state="configured" if matched else "not_configured",
            detail="Expected rule or setting was found." if matched else failure_detail,
        )

    def _has_rule(
        self,
        rules: str,
        *required_groups: tuple[str, ...],
        chain: str | None = None,
    ) -> bool:
        for line in rules.splitlines():
            if not line.startswith("-A "):
                continue
            try:
                tokens = split(line)
            except ValueError:
                continue
            if chain is not None and tokens[:2] != ["-A", chain]:
                continue
            if all(
                any(
                    tokens[index : index + len(group)] == list(group)
                    for index in range(len(tokens) - len(group) + 1)
                )
                for group in required_groups
            ):
                return True
        return False

    def _has_block_other_interfaces_rule(self, rules: str) -> bool:
        forward_rules = [
            line for line in rules.splitlines() if line.startswith("-A FORWARD ")
        ]
        for rule_index, line in enumerate(forward_rules):
            if not line.startswith("-A "):
                continue
            try:
                tokens = split(line)
            except ValueError:
                continue
            hotspot_in = self._contains_group(tokens, ("-i", self.hotspot_interface))
            blocked_action = self._contains_group(tokens, ("-j", "DROP")) or self._contains_group(
                tokens, ("-j", "REJECT")
            )
            non_vpn_out = any(
                tokens[index : index + 3] == ["!", "-o", self.interface]
                for index in range(len(tokens) - 2)
            ) or any(
                tokens[index : index + 3] == ["-o", "!", self.interface]
                for index in range(len(tokens) - 2)
            )
            if hotspot_in and blocked_action and non_vpn_out:
                earlier_unsafe_accept = any(
                    self._is_accept_that_can_bypass_block(earlier_rule)
                    for earlier_rule in forward_rules[:rule_index]
                )
                return not earlier_unsafe_accept
        return False

    def _is_accept_that_can_bypass_block(self, line: str) -> bool:
        try:
            tokens = split(line)
        except ValueError:
            return True
        if not self._contains_group(tokens, ("-j", "ACCEPT")):
            return False

        input_interface = self._option_value(tokens, "-i")
        output_interface = self._option_value(tokens, "-o")
        if input_interface is not None and input_interface != self.hotspot_interface:
            return False
        return output_interface != self.interface

    @staticmethod
    def _option_value(tokens: list[str], option: str) -> str | None:
        for index in range(len(tokens) - 1):
            if tokens[index] == option:
                return tokens[index + 1]
        return None

    def _has_dns_redirect_rule(self, rules: str) -> bool:
        return any(
            self._has_rule(
                rules,
                ("-i", self.hotspot_interface),
                ("--dport", "53"),
                ("-j", target),
                chain="PREROUTING",
            )
            for target in ("REDIRECT", "DNAT")
        )

    def _get_tunnel_unit_properties(self) -> dict[str, str]:
        result = self._run(
            [
                "systemctl",
                "show",
                "--no-pager",
                "--property=ActiveState",
                "--property=ActiveEnterTimestampMonotonic",
                f"wg-quick@{self.interface}",
            ]
        )
        if not result.ok:
            return {}
        properties: dict[str, str] = {}
        for line in result.output.splitlines():
            key, separator, value = line.partition("=")
            if separator:
                properties[key] = value
        return properties

    @staticmethod
    def _get_tunnel_uptime(properties: dict[str, str]) -> int | None:
        if properties.get("ActiveState") != "active":
            return None
        try:
            active_entered_us = int(properties["ActiveEnterTimestampMonotonic"])
        except (KeyError, ValueError):
            return None
        if active_entered_us <= 0:
            return None
        return max(0, int((time.monotonic_ns() // 1000 - active_entered_us) / 1_000_000))

    @staticmethod
    def _parse_endpoint(output: str) -> Endpoint | None:
        for line in output.splitlines():
            fields = line.split()
            if len(fields) < 2 or fields[1] == "(none)":
                continue
            endpoint = fields[1]
            try:
                if endpoint.startswith("["):
                    address, port = endpoint[1:].rsplit("]:", 1)
                else:
                    address, port = endpoint.rsplit(":", 1)
                ip = ipaddress.ip_address(address)
                return Endpoint(ip=str(ip), port=int(port))
            except (ValueError, TypeError):
                continue
        return None

    @staticmethod
    def _latest_handshake(output: str) -> int | None:
        timestamps = []
        for line in output.splitlines():
            fields = line.split()
            if len(fields) < 2:
                continue
            try:
                timestamp = int(fields[1])
            except ValueError:
                continue
            if timestamp > 0:
                timestamps.append(timestamp)
        return max(timestamps) if timestamps else None

    @staticmethod
    def _parse_transfer(output: str) -> tuple[int, int]:
        received = 0
        transmitted = 0
        for line in output.splitlines():
            fields = line.split()
            if len(fields) < 3:
                continue
            try:
                received += int(fields[1])
                transmitted += int(fields[2])
            except ValueError:
                continue
        return received, transmitted

    @staticmethod
    def _contains_group(tokens: list[str], group: tuple[str, ...]) -> bool:
        return any(
            tokens[index : index + len(group)] == list(group)
            for index in range(len(tokens) - len(group) + 1)
        )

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
            return _CommandResult(
                ok=False,
                output="",
                returncode=None,
                detail=str(error),
            )
        return _CommandResult(
            ok=result.returncode == 0,
            output=result.stdout,
            returncode=result.returncode,
            detail=result.stderr.strip() or None,
        )


class _CommandResult:
    def __init__(
        self,
        ok: bool,
        output: str,
        returncode: int | None,
        detail: str | None,
    ) -> None:
        self.ok = ok
        self.output = output
        self.returncode = returncode
        self.detail = detail
