import math
import unittest
from datetime import datetime, timedelta, timezone
from loglens.archive import Archive
from loglens.baseline import fit, score_hour, Profile
from loglens.events import Event

START = "2026-01-01T00:00:00Z"
END = "2026-01-01T04:00:00Z"

def event(i, hour, minute=0, actor="demo-1", kind="auth_failure", host="lab-0"):
    ts = datetime(2026,1,1,tzinfo=timezone.utc) + timedelta(hours=hour,minutes=minute)
    return Event(1,f"b-{i:05d}",ts.isoformat(),host,"192.0.2.1",actor,kind)

class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.history = [event(0,0),event(1,0,1),event(2,2),event(3,3,kind="auth_success")]
        self.baseline = fit(self.history,START,END)

    def test_zero_hours_included(self):
        profile = self.baseline.profiles[("demo-1","lab-0")]
        self.assertEqual(profile.mean,0.75)
        self.assertAlmostEqual(profile.stddev,math.sqrt(0.6875))
        self.assertEqual(self.baseline.hours,4)

    def test_zero_variance_floor(self):
        baseline = fit([event(0,0,kind="auth_success")], START, END)
        self.assertEqual(baseline.profiles[("demo-1","lab-0")],Profile(0.0,0.0))
        result = score_hour([event(i,4,i) for i in range(3)],baseline,END)[0]
        self.assertEqual(result.score,3)
        self.assertEqual(result.status,"anomalous")

    def test_anomaly_and_evidence(self):
        result = score_hour([event(i,4,i) for i in range(5)],self.baseline,END)[0]
        self.assertEqual(result.status,"anomalous")
        self.assertEqual(result.observed,5)
        self.assertEqual(len(result.evidence_ids),5)
        self.assertAlmostEqual(result.score,4.25)

    def test_normal(self):
        result = score_hour([event(10,4)],self.baseline,END)[0]
        self.assertEqual(result.status,"normal")

    def test_cold_start(self):
        result = score_hour([event(10,4,actor="new")],self.baseline,END)[0]
        self.assertEqual(result.status,"cold_start")
        self.assertIsNone(result.score)

    def test_leakage_prevented(self):
        with self.assertRaises(ValueError):
            fit([event(1,4)],START,END)
        with self.assertRaises(ValueError):
            score_hour([],self.baseline,START)
        with self.assertRaises(ValueError):
            score_hour([event(1,5)],self.baseline,END)

    def test_interval_validation(self):
        for end in ("2026-01-01T03:00:00Z","2026-01-01T04:30:00Z","2026-03-01T00:00:00Z"):
            with self.assertRaises(ValueError):
                fit([],START,end)

    def test_threshold_parameters(self):
        for threshold,min_count in ((float("nan"),3),(0,3),(True,3),(3,0)):
            with self.assertRaises(ValueError):
                score_hour([],self.baseline,END,threshold,min_count)

    def test_separate_hosts(self):
        results = score_hour([event(10,4,host="new"),event(11,4)],self.baseline,END)
        self.assertEqual([r.status for r in results],["normal","cold_start"])

    def test_minimum_count(self):
        score = score_hour([event(10,4)],self.baseline,END,threshold=.1,min_count=2)[0]
        self.assertEqual(score.status,"normal")

    def test_evidence_cap_and_order(self):
        items = [event(i,4,0) for i in range(200)]
        result = score_hour(reversed(items),self.baseline,END)[0]
        self.assertEqual(result.observed,200)
        self.assertEqual(len(result.evidence_ids),100)
        self.assertEqual(result.evidence_ids,tuple(sorted(result.evidence_ids)))

    def test_archive_integration(self):
        with Archive(":memory:") as archive:
            archive.store(self.history + [event(20+i,4,i) for i in range(5)])
            baseline = fit(archive.events(start=START,end=END),START,END)
            results = score_hour(archive.events(start=END,end="2026-01-01T05:00:00Z"),baseline,END)
            self.assertEqual(results[0].status,"anomalous")
