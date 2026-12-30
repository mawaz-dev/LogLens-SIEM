# LogLens-SIEM

LogLens-SIEM is an educational, defensive Security Information and Event Management laboratory. Its goal is to turn heterogeneous synthetic security events into normalized, searchable records, correlate related activity, produce explainable alerts and support incident investigation in a local web dashboard.

## Project status

Repository initialization. The features below are a development roadmap, not a claim that they have already been implemented.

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

Installation and working run/test commands will be added alongside the first implementation. This initial documentation does not require any software dependencies.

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
