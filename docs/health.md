# Archive health

Call `archive_health(archive, recent_limit=5)` with an already-open
`loglens.archive.Archive` instance. The helper reads the count, integrity
status, and a bounded sample of recent events. It does not change archive
contents. Error responses expose the exception type, not raw exception text
or database paths.
