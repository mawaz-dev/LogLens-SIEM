"""Non-destructive retention preview; this module never deletes records."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Iterable, Mapping, Any


def retention_preview(records: Iterable[Mapping[str, Any]], now: datetime,
                      keep_days: int = 30) -> dict[str, Any]:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    if not isinstance(keep_days, int) or isinstance(keep_days, bool) or not 1 <= keep_days <= 3650:
        raise ValueError("keep_days must be between 1 and 3650")
    cutoff = now.astimezone(timezone.utc) - timedelta(days=keep_days)
    eligible, retained, invalid = [], [], 0
    for record in records:
        raw = record.get("timestamp")
        try:
            stamp = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
            if stamp.tzinfo is None or stamp.utcoffset() is None:
                raise ValueError
            target = eligible if stamp.astimezone(timezone.utc) < cutoff else retained
            target.append(str(record.get("event_id", "")))
        except (TypeError, ValueError):
            invalid += 1
    return {"cutoff": cutoff.isoformat().replace("+00:00", "Z"),
            "keep_days": keep_days, "eligible_count": len(eligible),
            "retained_count": len(retained), "invalid_count": invalid,
            "eligible_event_ids": eligible}
