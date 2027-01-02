"""Small loopback-only read-only JSON API over a LogLens SQLite archive."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import sqlite3

MAX_LIMIT=100
def make_handler(database: str):
    db=str(Path(database).resolve())
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self): self.send_error(405)
        def do_PUT(self): self.send_error(405)
        def do_DELETE(self): self.send_error(405)
        def do_GET(self):
            parsed=urlparse(self.path)
            if parsed.path not in {"/health","/events"}:
                self.send_error(404); return
            if self.headers.get("Host","").split(":")[0] not in {"127.0.0.1","localhost"}:
                self.send_error(400); return
            if parsed.path=="/health": self._json({"status":"ok"}); return
            query=parse_qs(parsed.query,strict_parsing=True)
            if set(query)-{"actor","host","limit"}:
                self.send_error(400); return
            try: limit=int(query.get("limit",["50"])[0])
            except ValueError: self.send_error(400); return
            if not 1<=limit<=MAX_LIMIT: self.send_error(400); return
            sql="SELECT event_id,timestamp,host,actor,kind,source_ip FROM events WHERE 1=1"
            args=[]
            for key in ("actor","host"):
                if key in query:
                    if len(query[key])!=1 or len(query[key][0])>128: self.send_error(400); return
                    sql+=f" AND {key}=?"; args.append(query[key][0])
            sql+=" ORDER BY timestamp DESC,event_id LIMIT ?"; args.append(limit)
            try:
                con=sqlite3.connect(f"file:{db}?mode=ro",uri=True)
                con.row_factory=sqlite3.Row
                rows=[dict(r) for r in con.execute(sql,args)]
                con.close()
            except sqlite3.Error:
                self.send_error(500); return
            self._json({"count":len(rows),"events":rows})
        def _json(self,obj):
            body=json.dumps(obj,separators=(",",":")).encode()
            self.send_response(200); self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store")
            self.end_headers(); self.wfile.write(body)
        def log_message(self,*args): pass
    return Handler

def serve(database: str, host="127.0.0.1", port=8770):
    if host not in {"127.0.0.1","localhost"}: raise ValueError("API must bind to loopback")
    server=ThreadingHTTPServer((host,port),make_handler(database))
    server.serve_forever()
