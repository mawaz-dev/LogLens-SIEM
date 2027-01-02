"""Strict, bounded runtime configuration for the local LogLens-SIEM lab."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database: str = "lab.sqlite"
    api_host: str = "127.0.0.1"
    api_port: int = 8765
    max_records: int = 10000
    request_limit: int = 200


def load_settings(environ: dict[str, str] | None = None) -> Settings:
    env = os.environ if environ is None else environ
    host = env.get("LOGLENS_API_HOST", "127.0.0.1").strip()
    if host not in {"127.0.0.1", "::1", "localhost"}:
        raise ValueError("LOGLENS_API_HOST must be loopback-only")
    def integer(name: str, default: int, low: int, high: int) -> int:
        raw = env.get(name, str(default))
        try:
            value = int(raw)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} must be an integer") from exc
        if not low <= value <= high:
            raise ValueError(f"{name} must be between {low} and {high}")
        return value
    database = env.get("LOGLENS_DATABASE", "lab.sqlite").strip()
    if not database or "\x00" in database:
        raise ValueError("LOGLENS_DATABASE must be a non-empty path")
    return Settings(database, host,
                    integer("LOGLENS_API_PORT", 8765, 1024, 65535),
                    integer("LOGLENS_MAX_RECORDS", 10000, 1, 1000000),
                    integer("LOGLENS_REQUEST_LIMIT", 200, 1, 1000))
