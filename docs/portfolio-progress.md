# Implementation progress

| Patch | Scope |
|---|---|
| 01 | Strict versioned event schema, repeatable synthetic generator, and unit tests |
| 02 | Bounded JSONL and syslog-style parsing, reject accounting, normalization CLI |
| 03 | Indexed SQLite archive, atomic storage, duplicate/conflict accounting, query and integrity tests |
| 04 | Chronological authentication correlation, threshold crossings, grouped evidence, and integration tests |
| 05 | Hourly historical baselines, cold-start handling, leakage-safe scoring, and synthetic regression tests |
| 06 | Severity rationale, deterministic alert identity, evidence-linked SQLite storage, and deduplication |

All examples use fictional security events. CI and local test commands are documented in the README.
