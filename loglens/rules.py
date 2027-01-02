"""Validated, deterministic defensive rules for normalized LogLens events."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

ALLOWED_KINDS = {"auth_failure", "auth_success", "process_start", "network_connection"}
ALLOWED_FIELDS = {"kind", "host", "actor", "source_ip"}
@dataclass(frozen=True)
class Rule:
    rule_id: str
    field: str
    operator: str
    value: str
    minimum_count: int = 1
    window_seconds: int = 300

def validate_rule(raw: dict) -> Rule:
    if not isinstance(raw, dict) or set(raw) - {"rule_id","field","operator","value","minimum_count","window_seconds"}:
        raise ValueError("rule must be an object with documented fields only")
    rid, field, op, value = (raw.get(k) for k in ("rule_id","field","operator","value"))
    if not all(isinstance(x,str) and x.strip() for x in (rid,field,op,value)):
        raise ValueError("rule_id, field, operator and value must be non-empty strings")
    if field not in ALLOWED_FIELDS or op not in {"equals","not_equals"}:
        raise ValueError("unsupported field or operator")
    if field == "kind" and value not in ALLOWED_KINDS:
        raise ValueError("unsupported event kind")
    count, window = raw.get("minimum_count",1), raw.get("window_seconds",300)
    if type(count) is not int or not 1 <= count <= 10000:
        raise ValueError("minimum_count must be between 1 and 10000")
    if type(window) is not int or not 1 <= window <= 86400:
        raise ValueError("window_seconds must be between 1 and 86400")
    return Rule(rid,field,op,value,count,window)

def evaluate_rules(events: Iterable[dict], rules: Iterable[Rule]) -> list[dict]:
    rows = list(events)
    findings = []
    for rule in rules:
        matched = [e for e in rows if (str(e.get(rule.field,"")) == rule.value) == (rule.operator == "equals")]
        if len(matched) >= rule.minimum_count:
            findings.append({"rule_id":rule.rule_id,"match_count":len(matched),
                             "minimum_count":rule.minimum_count,
                             "evidence_ids":sorted(str(e["event_id"]) for e in matched if "event_id" in e)})
    return findings
