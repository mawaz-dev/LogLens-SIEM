# Investigation summary report

`build_report(summary, evidence_ids, evidence_limit=100)` returns a
deterministic, indented JSON document with schema version 1. Evidence IDs
are bounded and validated. The helper formats caller-supplied summary data;
it does not query the archive, infer incident severity, or certify an event
as malicious. Review report contents before sharing.
