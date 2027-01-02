# Patch 10 — Investigation dashboard

Open `web/index.html` in a browser after starting the Patch 09 API. The
responsive view supports actor/host filters, bounded recent-event retrieval,
accessible table output and visible request errors. Values are inserted with
textContent, not HTML parsing. The dashboard is read-only and uses synthetic
events. Browser smoke checks should verify the empty state, filter query,
HTTP error state and narrow viewport before any release claim.
