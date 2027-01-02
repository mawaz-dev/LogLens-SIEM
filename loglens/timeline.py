"""Deterministic event timeline and bounded analyst triage annotations."""
from __future__ import annotations
import sqlite3
def timeline(database: str, event_ids: list[str], limit: int=100) -> list[dict]:
    if not isinstance(event_ids,list) or len(event_ids)>100: raise ValueError("at most 100 event IDs")
    if type(limit) is not int or not 1<=limit<=100: raise ValueError("limit must be 1..100")
    ids=[]
    for value in event_ids:
        if not isinstance(value,str) or not value or len(value)>128: raise ValueError("invalid event ID")
        ids.append(value)
    if not ids:return []
    marks=",".join("?" for _ in ids)
    con=sqlite3.connect(f"file:{database}?mode=ro",uri=True);con.row_factory=sqlite3.Row
    try:
        rows=con.execute(f"SELECT event_id,timestamp,host,actor,kind,source_ip FROM events WHERE event_id IN ({marks}) ORDER BY timestamp,event_id LIMIT ?",[*ids,limit]).fetchall()
        return [dict(r) for r in rows]
    finally: con.close()
def save_triage_note(database: str, alert_id: str, note: str) -> None:
    raise PermissionError("the event archive is immutable; store analyst notes separately")
