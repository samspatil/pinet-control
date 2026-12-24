from datetime import datetime
from typing import Literal

from pydantic import BaseModel


CheckState = Literal["configured", "not_configured", "unknown"]


class Endpoint(BaseModel):
    ip: str
    port: int


class DnsCheck(BaseModel):
    configured_resolvers: list[str]
    tested_hostname: str
    resolved: bool | None
    detail: str | None = None


class ConnectivityCheck(BaseModel):
    tested: bool
    connected_through_vpn: bool | None
    route_uses_vpn_interface: bool | None
    detail: str | None = None


class SecurityCheck(BaseModel):
    state: CheckState
    detail: str


class KillSwitchCheck(BaseModel):
    rules_configured: bool | None
    effective_leak_prevention_verified: bool
    detail: str
    hotspot_to_vpn: SecurityCheck
    vpn_to_hotspot_established: SecurityCheck
    hotspot_to_other_interfaces_blocked: SecurityCheck
    vpn_nat: SecurityCheck
    dns_redirection: SecurityCheck
    ipv4_forwarding: SecurityCheck
    ipv6_forwarding_protection: SecurityCheck


class VpnStatus(BaseModel):
    connected: bool
    interface: str
    interface_exists: bool | None
    interface_up: bool | None
    endpoint: Endpoint | None
    latest_handshake: datetime | None
    handshake_age_seconds: int | None
    received_bytes: int
    transmitted_bytes: int
    tunnel_uptime_seconds: int | None
    public_ipv4: str | None
    dns: DnsCheck
    connectivity: ConnectivityCheck
    kill_switch: KillSwitchCheck
