# Patch 11 — Search and triage boundaries

The timeline helper retrieves a caller-selected set of at most 100 event IDs
from the archive in chronological order using bound SQL parameters and a
read-only connection. The archive remains immutable: the placeholder triage
note operation deliberately raises PermissionError rather than modifying
security evidence. Analyst annotations should be kept in a separately
permissioned store with its own retention and audit policy.
