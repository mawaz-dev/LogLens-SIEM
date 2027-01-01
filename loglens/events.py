"""Version 1 event contract with explicit UTC timestamps and bounded fields."""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from ipaddress import ip_address
import re
from typing import Any

KINDS = frozenset({"auth_success", "auth_failure", "file_access", "network_connection", "privilege_change"})
FIELDS = frozenset({"version", "event_id", "timestamp", "host", "source_ip", "actor", "kind"})
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.@-]{0,63}\Z")
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})\Z")


def canonical_timestamp(value: Any) -> str:
    if not isinstance(value, str) or not TIMESTAMP.fullmatch(value):
        raise ValueError("timestamp must be ISO-8601 with a timezone")
    try:
        dt = datetime.fromisoformat(value).astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError("invalid timestamp") from exc
    return dt.isoformat(timespec="microseconds").replace("+00:00", "Z")


def identifier(value: Any, field: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError(f"invalid {field}")
    return value


@dataclass(frozen=True, slots=True)
class Event:
    version: int
    event_id: str
    timestamp: str
    host: str
    source_ip: str
    actor: str
    kind: str

    def __post_init__(self) -> None:
        if type(self.version) is not int or self.version != 1:
            raise ValueError("unsupported event version")
        for field in ("event_id", "host", "actor"):
            identifier(getattr(self, field), field)
        object.__setattr__(self, "timestamp", canonical_timestamp(self.timestamp))
        if not isinstance(self.source_ip, str) or "%" in self.source_ip:
            raise ValueError("invalid source_ip")
        try:
            object.__setattr__(self, "source_ip", str(ip_address(self.source_ip)))
        except ValueError as exc:
            raise ValueError("invalid source_ip") from exc
        if not isinstance(self.kind, str) or self.kind not in KINDS:
            raise ValueError("unsupported event kind")

    @classmethod
    def from_dict(cls, data: Any) -> "Event":
        if not isinstance(data, dict) or data.keys() != FIELDS:
            raise ValueError("event must contain exactly the version 1 fields")
        return cls(**data)

    def to_dict(self) -> dict:
        return asdict(self)
