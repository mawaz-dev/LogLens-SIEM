"""Structured, explainable lab alerts with stable IDs and evidence-linked archival."""
import argparse
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
import hashlib
import json
from .archive import Archive, StoreStats
from .baseline import AnomalyScore, fit, score_hour, hour_start, utc, HOUR
from .correlation import Finding, correlate

ALERT_SCHEMA = """
CREATE TABLE IF NOT EXISTS alerts (
    alert_id TEXT PRIMARY KEY NOT NULL,
    timestamp TEXT NOT NULL,
    severity TEXT NOT NULL CHECK(severity IN ('medium','high')),
    rule TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS alerts_time ON alerts(timestamp,alert_id);
CREATE INDEX IF NOT EXISTS alerts_severity_time ON alerts(severity,timestamp,alert_id);
CREATE TABLE IF NOT EXISTS alert_evidence (
    alert_id TEXT NOT NULL REFERENCES alerts(alert_id),
    event_id TEXT NOT NULL REFERENCES events(event_id),
    ordinal INTEGER NOT NULL,
    PRIMARY KEY(alert_id,event_id),
    UNIQUE(alert_id,ordinal)
);
"""


def canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",",":"), allow_nan=False)


def stable_id(identity: dict) -> str:
    return "alert-v1-" + hashlib.sha256(canonical_json(identity).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Alert:
    alert_id: str
    rule: str
    severity: str
    timestamp: str
    actor: str
    host: str
    source_ip: str | None
    rationale: str
    evidence_ids: tuple[str, ...]
    details: dict


def from_finding(finding: Finding) -> Alert:
    if finding.rule == "repeated_auth_failure":
        severity = "medium"
        rationale = (f"{finding.threshold} authentication failures for the same actor, host and IP "
                     f"within {finding.window_seconds} seconds.")
    elif finding.rule == "success_after_failures":
        severity = "high"
        rationale = (f"Successful authentication after {finding.threshold} failures for the same actor, "
                     f"host and IP within {finding.window_seconds} seconds.")
    else:
        raise ValueError("unsupported finding rule")
    details = {"threshold":finding.threshold,"window_seconds":finding.window_seconds}
    identity = {"rule":finding.rule,"actor":finding.actor,"host":finding.host,
                "source_ip":finding.source_ip,"timestamp":finding.timestamp,
                "evidence_ids":finding.evidence_ids,**details}
    return Alert(stable_id(identity),finding.rule,severity,finding.timestamp,finding.actor,
                 finding.host,finding.source_ip,rationale,finding.evidence_ids,details)


def from_score(score: AnomalyScore) -> Alert | None:
    if score.status != "anomalous":
        return None
    if score.score is None or score.mean is None or score.stddev is None:
        raise ValueError("anomalous score lacks a baseline")
    severity = "high" if score.score >= 2*score.threshold else "medium"
    rationale = (f"{score.observed} failures in the scored UTC hour versus historical mean "
                 f"{score.mean:.2f}; standardized score {score.score:.2f} "
                 f"exceeds or meets threshold {score.threshold:g}.")
    details = {"observed":score.observed,"mean":score.mean,"stddev":score.stddev,
               "score":score.score,"threshold":score.threshold,"min_count":score.min_count,
               "train_start":score.train_start,"train_end":score.train_end,
               "evidence_truncated":len(score.evidence_ids)<score.observed}
    rule = "hourly_failure_anomaly"
    identity = {"rule":rule,"actor":score.actor,"host":score.host,"hour":score.hour,
                "train_start":score.train_start,"train_end":score.train_end,
                "threshold":score.threshold,"min_count":score.min_count}
    return Alert(stable_id(identity),rule,severity,score.hour,score.actor,score.host,
                 None,rationale,score.evidence_ids,details)


class AlertStore:
    """Persist alerts against the same archive; preserve original payload on collision."""
    def __init__(self, archive: Archive):
        self.connection = archive.connection
        self.connection.executescript(ALERT_SCHEMA)

    def save(self, alerts: Iterable[Alert]) -> StoreStats:
        stats = StoreStats()
        with self.connection:
            for alert in alerts:
                if not isinstance(alert, Alert):
                    raise TypeError("expected Alert")
                if not alert.evidence_ids or len(set(alert.evidence_ids)) != len(alert.evidence_ids):
                    raise ValueError("alert must have distinct evidence IDs")
                payload = canonical_json(asdict(alert))
                cursor = self.connection.execute(
                    "INSERT INTO alerts(alert_id,timestamp,severity,rule,payload) VALUES (?,?,?,?,?) "
                    "ON CONFLICT(alert_id) DO NOTHING",
                    (alert.alert_id,alert.timestamp,alert.severity,alert.rule,payload))
                if cursor.rowcount == 0:
                    original = self.connection.execute(
                        "SELECT payload FROM alerts WHERE alert_id=?",(alert.alert_id,)).fetchone()[0]
                    if original == payload:
                        stats.duplicate += 1
                    else:
                        stats.conflict += 1
                    continue
                self.connection.executemany("INSERT INTO alert_evidence VALUES (?,?,?)",
                    ((alert.alert_id,event_id,index) for index,event_id in enumerate(alert.evidence_ids)))
                stats.inserted += 1
        return stats

    def count(self) -> int:
        return self.connection.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]

    def alerts(self, *, severity: str | None = None, limit: int = 100) -> Iterator[dict]:
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("limit must be 1..1000")
        if severity not in (None,"medium","high"):
            raise ValueError("invalid severity")
        query = "SELECT payload FROM alerts"
        args = []
        if severity:
            query += " WHERE severity=?"
            args.append(severity)
        query += " ORDER BY timestamp DESC,alert_id LIMIT ?"
        args.append(limit)
        for row in self.connection.execute(query,args):
            yield json.loads(row[0])


def build_alerts(archive: Archive, train_start: str | None = None,
                 train_end: str | None = None, score_at: str | None = None) -> Iterator[Alert]:
    supplied = (train_start is not None,train_end is not None,score_at is not None)
    if any(supplied) and not all(supplied):
        raise ValueError("all three baseline interval parameters are required")
    for finding in correlate(archive.events()):
        yield from_finding(finding)
    if all(supplied):
        baseline = fit(archive.events(start=train_start,end=train_end),train_start,train_end)
        end = utc(hour_start(score_at)+HOUR)
        for score in score_hour(archive.events(start=score_at,end=end),baseline,score_at):
            alert = from_score(score)
            if alert is not None:
                yield alert


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True)
    parser.add_argument("--train-start")
    parser.add_argument("--train-end")
    parser.add_argument("--score-hour")
    parser.add_argument("--show",action="store_true")
    parser.add_argument("--severity",choices=("medium","high"))
    parser.add_argument("--limit",type=int,default=100)
    args = parser.parse_args()
    with Archive(args.db) as archive:
        store = AlertStore(archive)
        if args.show:
            for alert in store.alerts(severity=args.severity,limit=args.limit):
                print(canonical_json(alert))
        else:
            stats = store.save(build_alerts(archive,args.train_start,args.train_end,args.score_hour))
            print(canonical_json({"alerts":asdict(stats),"total":store.count()}))


if __name__ == "__main__":
    main()
