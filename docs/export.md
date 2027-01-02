# Safe JSONL export

Use `loglens.export.export_jsonl(records, limit=1000)` to create stable,
bounded JSON Lines output. Known credential-like field names are replaced
recursively with `[REDACTED]`. The input objects are not modified.

Redaction is a safeguard, not a guarantee that arbitrary personal data is
removed. Review exports before sharing and use fictional or explicitly
authorized records only.
