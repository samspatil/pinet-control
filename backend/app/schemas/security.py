from datetime import datetime

from pydantic import BaseModel

from app.schemas.vpn import KillSwitchCheck


class FirewallRule(BaseModel):
    packets: int
    bytes: int
    target: str
    protocol: str
    input_interface: str
    output_interface: str
    source: str
    destination: str


class SecurityStatus(BaseModel):
    updated_at: datetime
    kill_switch: KillSwitchCheck
    forwarding_rules: list[FirewallRule] | None
    nat_rules: list[str] | None
    ipv6_forwarding_rules: list[str] | None
    blocked_packets: int | None
    blocked_bytes: int | None
