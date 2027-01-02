# Patch 08 — Offline replay

Replay accepts bounded JSON Lines, requires event IDs and timezone-aware
timestamps, and produces deterministic chronological canonical JSONL plus a
SHA-256 digest. Equal timestamps are ordered by event ID. Input is capped at
16 MiB and each line at 64 KiB. Replay is offline and read-only; it never
connects to hosts or changes source records.
