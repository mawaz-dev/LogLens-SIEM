"""Historical hourly authentication-failure baselines, with explicit train/score split."""
import argparse
from collections import Counter
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
import json
import math
from .archive import Archive
from .events import Event, canonical_timestamp

HOUR = timedelta(hours=1)


def hour_start(value: str) -> datetime:
    dt = datetime.fromisoformat(canonical_timestamp(value))
    if dt.minute or dt.second or dt.microsecond:
        raise ValueError("time must be aligned to a UTC hour")
    return dt


def utc(dt: datetime) -> str:
    return canonical_timestamp(dt.isoformat())


@dataclass(frozen=True)
class Profile:
    mean: float
    stddev: float


@dataclass(frozen=True)
class Baseline:
    start: str
    end: str
    hours: int
    profiles: dict[tuple[str, str], Profile]


@dataclass(frozen=True)
class AnomalyScore:
    actor: str
    host: str
    hour: str
    train_start: str
    train_end: str
    observed: int
    mean: float | None
    stddev: float | None
    score: float | None
    status: str
    threshold: float
    min_count: int
    evidence_ids: tuple[str, ...]


def fit(events: Iterable[Event], start: str, end: str) -> Baseline:
    """Include zero-failure hours and all observed actor/host pairs."""
    begin, finish = hour_start(start), hour_start(end)
    hours = int((finish-begin)/HOUR)
    if not 4 <= hours <= 744:
        raise ValueError("training interval must be 4..744 complete hours")
    counts: dict[tuple[str,str], Counter[int]] = {}
    for event in events:
        t = datetime.fromisoformat(event.timestamp)
        if not begin <= t < finish:
            raise ValueError("training event outside training interval")
        bins = counts.setdefault((event.actor,event.host),Counter())
        if event.kind == "auth_failure":
            bins[int((t-begin)//HOUR)] += 1
    profiles = {}
    for key, bins in counts.items():
        mean = sum(bins.values()) / hours
        variance = max(0.0, sum(n*n for n in bins.values())/hours - mean*mean)
        profiles[key] = Profile(mean, math.sqrt(variance))
    return Baseline(utc(begin),utc(finish),hours,profiles)


def score_hour(events: Iterable[Event], baseline: Baseline, hour: str,
               threshold: float = 3.0, min_count: int = 3) -> list[AnomalyScore]:
    """Score only failure groups observed in a later, non-overlapping hour.

    Positive z-like scores use a one-event standard-deviation floor. Unknown
    actor/host groups are explicitly cold_start rather than assigned a score.
    """
    begin = hour_start(hour)
    if begin < hour_start(baseline.end):
        raise ValueError("scoring hour overlaps training history")
    if type(threshold) not in (int,float) or not math.isfinite(threshold) or not 0 < threshold <= 100:
        raise ValueError("threshold must be finite and in (0, 100]")
    if type(min_count) is not int or not 1 <= min_count <= 10000:
        raise ValueError("min_count must be 1..10000")
    groups: dict[tuple[str,str], list[str]] = {}
    for event in events:
        if not begin <= datetime.fromisoformat(event.timestamp) < begin+HOUR:
            raise ValueError("scoring event outside scoring hour")
        if event.kind == "auth_failure":
            groups.setdefault((event.actor,event.host),[]).append(event.event_id)
    results = []
    for (actor,host), ids in sorted(groups.items()):
        profile = baseline.profiles.get((actor,host))
        score = None if profile is None else (len(ids)-profile.mean)/max(1.0,profile.stddev)
        status = ("cold_start" if score is None else
                  "anomalous" if score >= threshold and len(ids) >= min_count else "normal")
        results.append(AnomalyScore(actor,host,utc(begin),baseline.start,baseline.end,len(ids),
                     None if profile is None else profile.mean,
                     None if profile is None else profile.stddev,score,status,float(threshold),
                     min_count,tuple(sorted(ids)[:100])))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True)
    parser.add_argument("--train-start",required=True)
    parser.add_argument("--train-end",required=True)
    parser.add_argument("--score-hour",required=True)
    parser.add_argument("--threshold",type=float,default=3.0)
    parser.add_argument("--min-count",type=int,default=3)
    args = parser.parse_args()
    with Archive(args.db) as archive:
        baseline = fit(archive.events(start=args.train_start,end=args.train_end),args.train_start,args.train_end)
        for result in score_hour(archive.events(start=args.score_hour,end=utc(hour_start(args.score_hour)+HOUR)),
                                 baseline,args.score_hour,args.threshold,args.min_count):
            print(json.dumps(asdict(result),sort_keys=True,allow_nan=False))


if __name__ == "__main__":
    main()
