"""Bounded, deterministic offline replay for normalized JSONL events."""
from __future__ import annotations
import hashlib, json
from datetime import datetime

MAX_BYTES = 16 * 1024 * 1024
MAX_LINE = 64 * 1024

def replay_bytes(payload: bytes) -> dict:
    if not isinstance(payload,bytes) or len(payload)>MAX_BYTES:
        raise ValueError("replay payload exceeds byte limit")
    events=[]
    for number,line in enumerate(payload.splitlines(),1):
        if len(line)>MAX_LINE: raise ValueError(f"line {number} exceeds limit")
        if not line.strip(): continue
        try: event=json.loads(line)
        except (UnicodeDecodeError,json.JSONDecodeError) as exc: raise ValueError(f"invalid JSON on line {number}") from exc
        if not isinstance(event,dict) or not isinstance(event.get("event_id"),str) or not isinstance(event.get("timestamp"),str):
            raise ValueError(f"invalid event shape on line {number}")
        try: stamp=datetime.fromisoformat(event["timestamp"].replace("Z","+00:00"))
        except ValueError as exc: raise ValueError(f"invalid timestamp on line {number}") from exc
        if stamp.tzinfo is None: raise ValueError(f"timestamp lacks timezone on line {number}")
        events.append((stamp,event))
    ordered=sorted(events,key=lambda pair:(pair[0],pair[1]["event_id"]))
    canonical=b"".join((json.dumps(e,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode() for _,e in ordered)
    return {"event_count":len(ordered),"sha256":hashlib.sha256(canonical).hexdigest(),
            "event_ids":[e["event_id"] for _,e in ordered],"canonical_jsonl":canonical.decode()}
