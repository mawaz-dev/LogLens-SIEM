"""Generate deterministic fictional events using documentation-only IP ranges."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import random
from collections.abc import Iterator
from .events import Event

START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def generate(count: int = 100, seed: int = 42) -> Iterator[Event]:
    if type(count) is not int or not 0 <= count <= 100_000:
        raise ValueError("count must be between 0 and 100000")
    rng = random.Random(seed)
    for i in range(count):
        # Repeatable simulated authentication cluster every 20 records.
        clustered = i % 20 < 5
        yield Event(
            1, f"sim-{seed}-{i:06d}", (START + timedelta(seconds=30*i)).isoformat(),
            f"lab-{i % 3}" if not clustered else "lab-0",
            f"192.0.2.{rng.randint(1, 200)}" if not clustered else "198.51.100.10",
            f"demo-{rng.randint(1, 10)}" if not clustered else "demo-1",
            "auth_failure" if clustered else rng.choice(
                ["auth_success", "file_access", "network_connection", "privilege_change"]),
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not 0 <= args.count <= 100_000 or not 0 <= args.seed <= 2**31-1:
        parser.error("count or seed outside supported range")
    for event in generate(args.count, args.seed):
        print(json.dumps(event.to_dict(), sort_keys=True))


if __name__ == "__main__":
    main()
