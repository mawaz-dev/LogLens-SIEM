"""Read-only archive health reporting."""
from __future__ import annotations

from typing import Any


def archive_health(archive: Any, recent_limit: int = 5) -> dict[str, Any]:
    if not isinstance(recent_limit, int) or isinstance(recent_limit, bool) or not 0 <= recent_limit <= 100:
        raise ValueError("recent_limit must be between 0 and 100")
    try:
        count = archive.count()
        integrity = archive.integrity()
        recent = list(archive.events(limit=recent_limit)) if recent_limit else []
        if not isinstance(count, int) or count < 0:
            raise ValueError("archive returned an invalid count")
        return {"status": "ok" if integrity == "ok" else "degraded",
                "event_count": count, "integrity": integrity,
                "recent_events": recent}
    except Exception as exc:
        return {"status": "error", "error_type": type(exc).__name__,
                "event_count": None, "integrity": None, "recent_events": []}
