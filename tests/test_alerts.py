from dataclasses import replace
from datetime import datetime,timedelta,timezone
import sqlite3
import tempfile
from pathlib import Path
import unittest
from loglens.alerts import AlertStore, build_alerts, from_finding, from_score
from loglens.archive import Archive, StoreStats
from loglens.baseline import fit,score_hour
from loglens.correlation import correlate
from loglens.events import Event
from loglens.synthetic import generate

def event(i,hour,minute=0,kind="auth_failure"):
    ts = datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(hours=hour,minutes=minute)
    return Event(1,f"a-{i:04d}",ts.isoformat(),"lab-0","192.0.2.1","demo-1",kind)

class AlertTests(unittest.TestCase):
    def setUp(self):
        self.archive = Archive(":memory:")
        self.addCleanup(self.archive.close)
        self.events = list(generate(100))
        self.archive.store(self.events)
        self.store = AlertStore(self.archive)
        self.alerts = list(build_alerts(self.archive))

    def test_correlation_id_stability(self):
        self.assertEqual(self.alerts,list(build_alerts(self.archive)))
        self.assertEqual(len(self.alerts),5)
        self.assertEqual(len({a.alert_id for a in self.alerts}),5)
        self.assertTrue(all(a.severity=="medium" and a.rationale for a in self.alerts))

    def test_success_severity(self):
        items = [event(i,0,i) for i in range(2)] + [event(3,0,2,"auth_success")]
        alerts = [from_finding(f) for f in correlate(items,2,120)]
        self.assertEqual([a.severity for a in alerts],["medium","high"])

    def test_insert_and_replay(self):
        self.assertEqual(self.store.save(self.alerts),StoreStats(inserted=5))
        self.assertEqual(self.store.save(self.alerts),StoreStats(duplicate=5))
        self.assertEqual(self.store.count(),5)
        self.assertTrue(self.archive.integrity())

    def test_evidence_links(self):
        self.store.save(self.alerts)
        for alert in self.alerts:
            rows = self.archive.connection.execute(
                "SELECT event_id FROM alert_evidence WHERE alert_id=? ORDER BY ordinal",(alert.alert_id,))
            self.assertEqual(tuple(row[0] for row in rows),alert.evidence_ids)

    def test_missing_evidence_rolls_back(self):
        bad = replace(self.alerts[1],evidence_ids=("nonexistent",))
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.save([self.alerts[0],bad])
        self.assertEqual(self.store.count(),0)

    def test_conflict_keeps_original(self):
        alert = self.alerts[0]
        self.store.save([alert])
        self.assertEqual(self.store.save([replace(alert,rationale="different")]),StoreStats(conflict=1))
        self.assertEqual(list(self.store.alerts())[0]["rationale"],alert.rationale)

    def test_filter_and_limit(self):
        self.store.save(self.alerts)
        self.assertEqual(len(list(self.store.alerts(severity="medium",limit=2))),2)
        self.assertEqual(list(self.store.alerts(severity="high")),[])
        for kwargs in ({"severity":"invalid"},{"limit":0},{"limit":1001}):
            with self.assertRaises(ValueError):
                list(self.store.alerts(**kwargs))

    def test_anomaly_conversion(self):
        start,end = "2026-01-01T00:00:00Z","2026-01-01T04:00:00Z"
        baseline = fit([event(100,0,kind="auth_success")],start,end)
        items = [event(i,4,i) for i in range(6)]
        score = score_hour(items,baseline,end)[0]
        alert = from_score(score)
        self.assertEqual(alert.severity,"high")
        self.assertEqual(alert.rule,"hourly_failure_anomaly")
        self.assertEqual(from_score(score),alert)
        self.assertIsNone(from_score(score_hour(items[:1],baseline,end)[0]))

    def test_combined_archive(self):
        with Archive(":memory:") as archive:
            history = [event(100,0,kind="auth_success")]
            recent = [event(i,4,i) for i in range(6)]
            archive.store(history+recent)
            store = AlertStore(archive)
            alerts = list(build_alerts(archive,"2026-01-01T00:00:00Z","2026-01-01T04:00:00Z",
                                       "2026-01-01T04:00:00Z"))
            self.assertTrue(any(a.rule=="hourly_failure_anomaly" for a in alerts))
            self.assertEqual(store.save(alerts).inserted,len(alerts))
            self.assertEqual(store.save(alerts).duplicate,len(alerts))

    def test_partial_baseline_params_rollback(self):
        with self.assertRaises(ValueError):
            self.store.save(build_alerts(self.archive,train_start="2026-01-01T00:00:00Z"))
        self.assertEqual(self.store.count(),0)

    def test_persisted_alerts(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder)/"archive.sqlite")
            with Archive(path) as archive:
                archive.store(self.events)
                AlertStore(archive).save(build_alerts(archive))
            with Archive(path) as archive:
                store = AlertStore(archive)
                self.assertEqual(store.count(),5)
                self.assertEqual(store.save(build_alerts(archive)).duplicate,5)
