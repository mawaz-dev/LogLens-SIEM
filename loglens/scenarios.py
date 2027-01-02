"""Small deterministic fictional scenarios for defensive investigation practice."""
from datetime import datetime, timedelta, timezone

def build_scenario(name: str, seed: int = 7) -> list[dict]:
    if name not in {"normal", "repeated_failures", "failure_then_success"}:
        raise ValueError("unknown scenario")
    if not isinstance(seed, int) or isinstance(seed, bool) or not 0 <= seed <= 2**31 - 1:
        raise ValueError("seed must be a non-negative 32-bit integer")
    start = datetime(2027, 1, 1, tzinfo=timezone.utc)
    kinds = (["auth_success"] * 5 if name == "normal" else
             ["auth_failure"] * 5 if name == "repeated_failures" else
             ["auth_failure"] * 4 + ["auth_success"])
    return [{
        "version": 1,
        "event_id": f"scenario-{name}-{seed}-{i:03d}",
        "timestamp": (start + timedelta(seconds=i * 15 + seed % 7)).isoformat().replace("+00:00", "Z"),
        "host": "lab-workstation-01", "source_ip": "192.0.2.10",
        "actor": "fictional-analyst", "kind": kind
    } for i, kind in enumerate(kinds)]
