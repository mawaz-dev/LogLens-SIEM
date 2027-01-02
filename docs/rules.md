# Patch 07 — Validated defensive rules

Rules are data, not executable expressions. Only four normalized event fields and
two string comparison operators are accepted. Unknown keys, unsupported event
kinds, empty strings, and out-of-range count/window values fail closed. The
pure evaluator returns stable rule IDs, match counts, and sorted event evidence.
It does not execute commands, query remote hosts, or take containment actions.

Run: `python -m unittest tests.test_rules -v` (or normal discovery).
