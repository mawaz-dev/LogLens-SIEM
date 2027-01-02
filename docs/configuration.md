# Runtime configuration

```sh
LOGLENS_DATABASE=lab.sqlite
LOGLENS_API_HOST=127.0.0.1
LOGLENS_API_PORT=8765
LOGLENS_MAX_RECORDS=10000
LOGLENS_REQUEST_LIMIT=200
```

Use `loglens.config.load_settings()` to parse these values. The API host
is deliberately restricted to loopback addresses; limits are validated before
use. Defaults are suitable for a small local synthetic-data lab. This module
does not read secrets or print environment contents.
