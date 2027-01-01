"""Deterministic, explainable authentication-event correlation."""
import argparse
from collections import deque
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
import json
from .archive import Archive
from .events import Event


@dataclass(frozen=True, slots=True)
class Finding:
    rule: str
    actor: str
    host: str
    source_ip: str
    timestamp: str
    window_seconds: int
    threshold: int
    evidence_ids: tuple[str, ...]


def correlate(events: Iterable[Event], threshold: int = 4,
              window_seconds: int = 120) -> Iterator[Finding]:
    """Emit threshold crossings and success after a burst for identical actor/host/IP.

    Input must be ordered by (canonical UTC timestamp, event_id). Boundary events
    exactly window_seconds old are included. Evidence is capped to threshold
    failures, plus a success event for the second rule.
    """
    if type(threshold) is not int or not 2 <= threshold <= 100:
        raise ValueError("threshold must be 2..100")
    if type(window_seconds) is not int or not 1 <= window_seconds <= 3600:
        raise ValueError("window_seconds must be 1..3600")
    window = timedelta(seconds=window_seconds)
    groups: dict[tuple[str,str,str], deque] = {}
    previous = None
    for event in events:
        order = (event.timestamp, event.event_id)
        if previous is not None and order <= previous:
            raise ValueError("events must be unique and chronologically ordered")
        previous = order
        if event.kind not in {"auth_failure", "auth_success"}:
            continue
        now = datetime.fromisoformat(event.timestamp)
        key = (event.actor,event.host,event.source_ip)
        recent = groups.setdefault(key, deque(maxlen=threshold))
        while recent and now - recent[0][0] > window:
            recent.popleft()
        if event.kind == "auth_failure":
            was_burst = len(recent) == threshold
            recent.append((now,event.event_id))
            if not was_burst and len(recent) == threshold:
                yield Finding("repeated_auth_failure", *key, event.timestamp,
                              window_seconds, threshold, tuple(e[1] for e in recent))
        else:
            if len(recent) == threshold:
                yield Finding("success_after_failures", *key, event.timestamp,
                              window_seconds, threshold, (*[e[1] for e in recent],event.event_id))
            groups.pop(key, None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--threshold", type=int, default=4)
    parser.add_argument("--window-seconds", type=int, default=120)
    args = parser.parse_args()
    with Archive(args.db) as archive:
        for finding in correlate(archive.events(), args.threshold, args.window_seconds):
            print(json.dumps(asdict(finding), sort_keys=True))


if __name__ == "__main__":
    main()
