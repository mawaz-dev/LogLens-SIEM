"""Versioned JSON summary formatting for local investigation reports."""
import json
from typing import Any, Iterable, Mapping

def build_report(summary: Mapping[str, Any], evidence_ids: Iterable[str] = (),
                 evidence_limit: int = 100) -> str:
    if not isinstance(evidence_limit, int) or isinstance(evidence_limit, bool) or not 0 <= evidence_limit <= 1000:
        raise ValueError("evidence_limit must be between 0 and 1000")
    evidence = []
    for item in evidence_ids:
        if len(evidence) >= evidence_limit:
            raise ValueError("evidence limit exceeded")
        if not isinstance(item, str) or not item or len(item) > 128:
            raise ValueError("evidence IDs must be non-empty strings of at most 128 characters")
        evidence.append(item)
    payload = {"schema_version": 1, "summary": dict(summary), "evidence_ids": evidence}
    return json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
