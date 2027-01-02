# Patch 09 — Read-only local API

Run `python scripts/serve_api.py lab.sqlite`, then open
`http://127.0.0.1:8770/health` or `/events?actor=demo-1&limit=20`.
The API binds only to loopback, permits GET only, caps responses at 100 rows,
uses parameterized SQL and opens SQLite in read-only mode. The event query
expects the archive table created by Patch 03. Do not expose this lab API to
a public network; it has no user authentication.
