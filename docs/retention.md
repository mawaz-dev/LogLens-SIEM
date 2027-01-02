# Retention preview

`retention_preview(records, now, keep_days=30)` returns a report of records
older than the UTC cutoff. It is deliberately preview-only: it does not open
the database, delete records, or mutate input objects. Invalid or timezone-free
timestamps are counted separately and are never classified as eligible.

Review retention requirements and legal obligations before any future
destructive retention implementation.
