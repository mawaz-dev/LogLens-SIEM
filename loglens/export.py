"""Bounded, deterministic export for synthetic or approved lab records."""
from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from typing import Any

SENSITIVE_KEYS = frozenset({
    "password", "passwd", "token", "access_token", "refresh_token",
    "authorization", "cookie", "session", "secret", "api_key",
})


def redact(value: Any) -> Any:
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            name = str(key)
            result[name] = "[REDACTED]" if name.lower() in SENSITIVE_KEYS else redact(item)
        return result
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    return value


def export_jsonl(records: Iterable[Mapping[str, Any]], limit: int = 1000) -> str:
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100000:
        raise ValueError("limit must be an integer between 1 and 100000")
    lines = []
    for index, record in enumerate(records):
        if index >= limit:
            raise ValueError("record limit exceeded")
        if not isinstance(record, Mapping):
            raise ValueError("every record must be an object")
        lines.append(json.dumps(redact(record), sort_keys=True,
                                separators=(",", ":"), ensure_ascii=False))
    return "\n".join(lines) + ("\n" if lines else "")
