# LogLens-SIEM

LogLens-SIEM is an educational, defensive Security Information and Event Management laboratory. Its goal is to turn heterogeneous synthetic security events into normalized, searchable records, correlate related activity, produce explainable alerts and support incident investigation in a local web dashboard.

## Project status

Patches 01–06 implement validated events, ingestion, indexed storage, correlation, historical anomaly scoring, and deduplicated explainable alerts. Later roadmap items are planned, not yet implemented.

## Intended architecture

```text
Synthetic event sources
        |
        v
Validated ingestion and normalization
        |
        v
Indexed event archive ---> Correlation and anomaly analysis
        |                            |
        v                            v
Read-only research API <---- Explainable alert store
        |
        v
Responsive investigation dashboard
```

## Planned development setup

- Python 3.12 for parsing, analysis, and tests
- SQLite for durable local research storage
- HTML, CSS, and JavaScript for the dashboard
- GitHub Actions for automated checks
- Docker for reproducible local execution when the deployment milestone is ready

Clone the repository to follow development:

```sh
git clone https://github.com/mawaz-dev/LogLens-SIEM.git
cd LogLens-SIEM
```

Python 3.12 is sufficient for the implemented features; there are no third-party dependencies.

Run the unit tests and generate 100 fictional events in JSON Lines format:

```sh
python -m unittest discover -s tests -v
python -m loglens.synthetic --count 100 --seed 42 > events.jsonl
```

Every event has version, unique event_id, UTC timestamp, host, source_ip, actor and kind. Only documented event kinds are accepted; unknown fields and invalid timestamps are rejected. The generator uses documentation-only IP ranges and a repeatable simulated authentication-failure pattern. See [implementation progress](docs/portfolio-progress.md).

## Normalize logs

```sh
python -m loglens.synthetic --count 100 | python -m loglens.ingest > normalized.jsonl
```

The normalizer reads binary input incrementally (8 KiB maximum record body), canonicalizes events, and writes valid JSON Lines to stdout. Rejected records are counted by reason on stderr without echoing their raw contents.

In addition to JSON Lines, it accepts the following deliberately limited syslog-style subset (not a complete RFC 5424 parser):

```text
<34>1 2026-01-01T00:00:00Z lab-0 loglens - sim-42-000000 - actor=demo-1 source_ip=198.51.100.10 kind=auth_failure
```

Use `--format jsonl` or `--format syslog` to enforce a single input format.

## Archive normalized events

```sh
python -m loglens.synthetic --count 100 | python -m loglens.archive --db lab.sqlite
python -m loglens.synthetic --count 100 | python -m loglens.archive --db lab.sqlite
```

The first run inserts 100 records. The second reports 100 duplicates without overwriting anything. A repeated event ID with different content counts as a conflict; the original remains intact. The archive validates events before storage and rolls back a transaction if ingestion fails unexpectedly.

Query via Python:

```python
from loglens.archive import Archive
with Archive("lab.sqlite") as archive:
    print(archive.count(), archive.integrity())
    for event in archive.events(actor="demo-1", limit=5):
        print(event)
```

Timestamp bounds use UTC and a half-open interval [start, end). Indexes cover time, actor/time and host/time. SQLite is intended for local lab use.

## Correlate authentication events

```sh
python -m loglens.correlation --db lab.sqlite --threshold 4 --window-seconds 120
```

Each result includes the rule, actor, host, source IP, UTC timestamp, threshold, window length and exact event IDs. Failures are grouped by actor, host and source IP. A threshold crossing emits a finding; a subsequent success within the same failure window emits a second finding and resets the group. Events exactly on the window boundary count. The correlation retains at most the configured number of failures per observed group; it is designed for finite lab data, not unbounded live collection.

A finding is a research signal, not proof of compromise.

## Compare hourly activity with historical baselines

Generate five hours of fictional logs, train on four hours and score the fifth:

```sh
python -m loglens.synthetic --count 600 | python -m loglens.archive --db baseline.sqlite
python -m loglens.baseline --db baseline.sqlite \
  --train-start 2026-01-01T00:00:00Z --train-end 2026-01-01T04:00:00Z \
  --score-hour 2026-01-01T04:00:00Z
```

Each actor/host profile measures hourly authentication-failure counts across 4–744 complete UTC hours, including zero-count hours. A later hour is scored using (observed − historical mean) / max(1, historical population standard deviation). The default anomaly rule requires score ≥ 3 and at least three failures. New actor/host groups are marked cold_start with no numerical score. Up to 100 evidence IDs are retained. No data from the scored hour enters its baseline.

This transparent heuristic is not trained or validated on real security operations. Regular synthetic traffic may yield no anomalies; tests additionally exercise injected synthetic bursts.

## Generate and inspect alerts

```sh
python -m loglens.alerts --db lab.sqlite
python -m loglens.alerts --db lab.sqlite
python -m loglens.alerts --db lab.sqlite --show --severity medium --limit 5
```

The first run saves correlation alerts, and a repeat reports duplicates. Each alert has a deterministic versioned SHA-256 ID, rule, severity, timestamp, actor, host, rationale, and evidence IDs linked to the archived event rows via foreign keys. Duplicate payloads are skipped; a different payload with the same ID is counted as a conflict and does not overwrite the original. A transaction rolls back on missing evidence.

For combined correlation and hourly-anomaly alerts, supply all three baseline parameters:

```sh
python -m loglens.alerts --db baseline.sqlite \
  --train-start 2026-01-01T00:00:00Z --train-end 2026-01-01T04:00:00Z \
  --score-hour 2026-01-01T04:00:00Z
```

Repeated failures receive medium severity; success following the failure threshold receives high severity. Anomalous hourly scores receive medium severity, or high if the score is at least twice the configured threshold. These labels prioritize simulated investigation only; they are not validated risk ratings. Cold-start and normal scores do not create alerts.

## Development roadmap

| Patch | Planned milestone |
|---|---|
| 01 | Versioned event schema, deterministic synthetic logs, and validation tests |
| 02 | Bounded JSON Lines and syslog-style normalization with reject accounting |
| 03 | Indexed SQLite archive with idempotent ingestion and integrity checks |
| 04 | Deterministic timestamp-window correlation and explainable evidence |
| 05 | Historical activity baselines and anomaly scoring |
| 06 | Structured alerts, severity rationale, and deduplication |
| 07 | Validated configurable defensive rules and regression fixtures |
| 08 | Offline chronological replay and reproducibility verification |
| 09 | Bounded read-only event and alert API |
| 10 | Responsive investigation dashboard with browser smoke tests |
| 11 | Search, filters, linked event timelines, and triage workflows |
| 12 | Synthetic evaluation, false-positive analysis, and robustness reporting |
| 13 | Containerized local execution and integration tests |
| 14 | Reproducible investigation examples, genuine screenshots, and walkthrough |
| 15 | End-to-end verification, documentation audit, and release readiness |

## Responsible use

Designed for defensive education and research on fictional logs or data the operator is authorized to analyze. Do not ingest credentials, session tokens, private user data, or unauthorized production logs. Synthetic scenarios cannot establish real-world detection effectiveness. This lab does not perform exploitation, active scanning, or automatic containment.

