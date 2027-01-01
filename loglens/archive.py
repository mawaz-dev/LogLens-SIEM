"""Indexed local SQLite archive with transactional, idempotent ingestion."""
import argparse
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, asdict
import json
import sqlite3
import sys
from .events import Event, canonical_timestamp, identifier
from .ingest import IngestStats, normalize

COLUMNS = "version,event_id,timestamp,host,source_ip,actor,kind"
SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY NOT NULL,
    version INTEGER NOT NULL CHECK(version=1),
    timestamp TEXT NOT NULL,
    host TEXT NOT NULL,
    source_ip TEXT NOT NULL,
    actor TEXT NOT NULL,
    kind TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_time ON events(timestamp,event_id);
CREATE INDEX IF NOT EXISTS events_actor_time ON events(actor,timestamp,event_id);
CREATE INDEX IF NOT EXISTS events_host_time ON events(host,timestamp,event_id);
"""


@dataclass
class StoreStats:
    inserted: int = 0
    duplicate: int = 0
    conflict: int = 0


class Archive:
    def __init__(self, path: str):
        self.connection = sqlite3.connect(path, timeout=5)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys=ON")
        self.connection.executescript(SCHEMA)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self.connection.close()

    def store(self, events: Iterable[Event]) -> StoreStats:
        """Write a stream atomically. Conflicting IDs are counted, never overwritten."""
        stats = StoreStats()
        with self.connection:
            for event in events:
                if not isinstance(event, Event):
                    raise TypeError("archive accepts validated Event objects")
                values = event.to_dict()
                cursor = self.connection.execute(
                    f"INSERT INTO events ({COLUMNS}) VALUES (:version,:event_id,:timestamp,:host,:source_ip,:actor,:kind) "
                    "ON CONFLICT(event_id) DO NOTHING", values)
                if cursor.rowcount == 1:
                    stats.inserted += 1
                else:
                    row = self.connection.execute(f"SELECT {COLUMNS} FROM events WHERE event_id=?", (event.event_id,)).fetchone()
                    if dict(row) == values:
                        stats.duplicate += 1
                    else:
                        stats.conflict += 1
        return stats

    def events(self, *, start: str | None = None, end: str | None = None,
               actor: str | None = None, host: str | None = None,
               limit: int | None = None) -> Iterator[Event]:
        """Stream matching events ordered by UTC timestamp and ID; end is exclusive."""
        where, args = [], []
        if start is not None:
            start = canonical_timestamp(start)
            where.append("timestamp >= ?")
            args.append(start)
        if end is not None:
            end = canonical_timestamp(end)
            where.append("timestamp < ?")
            args.append(end)
        if start is not None and end is not None and start >= end:
            raise ValueError("start must precede end")
        for field, value in (("actor", actor), ("host", host)):
            if value is not None:
                where.append(field + " = ?")
                args.append(identifier(value, field))
        sql = f"SELECT {COLUMNS} FROM events" + (" WHERE " + " AND ".join(where) if where else "")
        sql += " ORDER BY timestamp,event_id"
        if limit is not None:
            if type(limit) is not int or not 1 <= limit <= 100_000:
                raise ValueError("limit must be 1..100000")
            sql += " LIMIT ?"
            args.append(limit)
        for row in self.connection.execute(sql, args):
            yield Event.from_dict(dict(row))

    def count(self) -> int:
        return self.connection.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    def integrity(self) -> bool:
        return [row[0] for row in self.connection.execute("PRAGMA integrity_check")] == ["ok"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--format", choices=("auto", "jsonl", "syslog"), default="auto")
    args = parser.parse_args()
    stats = IngestStats()
    with Archive(args.db) as archive:
        result = archive.store(normalize(sys.stdin.buffer, stats, args.format))
        print(json.dumps({"normalization": stats.report(), "archive": asdict(result),
                          "total": archive.count(), "integrity_ok": archive.integrity()}, sort_keys=True))


if __name__ == "__main__":
    main()
