"""Bounded normalization of JSON Lines or a documented syslog-style format."""
import argparse
from collections import Counter
from collections.abc import Iterator
from typing import BinaryIO
from dataclasses import dataclass, field
import json
import re
import sys
from .events import Event

MAX_LINE = 8192
SYSLOG = re.compile(
    r"<(?P<priority>\d{1,3})>1 (?P<timestamp>\S+) (?P<host>\S+) loglens - "
    r"(?P<event_id>\S+) - actor=(?P<actor>\S+) source_ip=(?P<source_ip>\S+) kind=(?P<kind>\S+)\Z"
)


@dataclass
class IngestStats:
    accepted: int = 0
    rejected: Counter[str] = field(default_factory=Counter)

    def report(self) -> dict:
        return {"accepted": self.accepted, "rejected": sum(self.rejected.values()),
                "reason_counts": dict(sorted(self.rejected.items()))}


def unique_object(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def parse_line(line: str, format: str = "auto") -> Event:
    if format not in ("auto", "jsonl", "syslog"):
        raise ValueError("unknown format")
    if format == "jsonl" or (format == "auto" and line.lstrip().startswith("{")):
        return Event.from_dict(json.loads(line, object_pairs_hook=unique_object))
    match = SYSLOG.fullmatch(line)
    if not match:
        raise ValueError("unsupported syslog-style record")
    fields = match.groupdict()
    if int(fields.pop("priority")) > 191:
        raise ValueError("invalid priority")
    return Event.from_dict({"version": 1, **fields})


def normalize(stream: BinaryIO, stats: IngestStats, format: str = "auto",
              max_line: int = MAX_LINE) -> Iterator[Event]:
    if type(max_line) is not int or not 1 <= max_line <= MAX_LINE:
        raise ValueError("invalid line limit")
    if format not in ("auto", "jsonl", "syslog"):
        raise ValueError("unknown format")
    while raw := stream.readline(max_line + 2):
        if len(raw.rstrip(b"\r\n")) > max_line or (len(raw) == max_line+2 and not raw.endswith(b"\n")):
            while raw and not raw.endswith(b"\n"):
                raw = stream.readline(max_line + 2)
            stats.rejected["line_too_long"] += 1
            continue
        try:
            line = raw.decode("utf-8").rstrip("\r\n")
        except UnicodeDecodeError:
            stats.rejected["invalid_utf8"] += 1
            continue
        if not line.strip():
            stats.rejected["empty_line"] += 1
            continue
        try:
            event = parse_line(line, format)
        except (ValueError, RecursionError):
            stats.rejected["invalid_record"] += 1
            continue
        stats.accepted += 1
        yield event


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("auto", "jsonl", "syslog"), default="auto")
    args = parser.parse_args()
    stats = IngestStats()
    for event in normalize(sys.stdin.buffer, stats, args.format):
        print(json.dumps(event.to_dict(), sort_keys=True))
    print(json.dumps(stats.report(), sort_keys=True), file=sys.stderr)


if __name__ == "__main__":
    main()
