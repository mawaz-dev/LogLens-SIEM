from dataclasses import replace
from datetime import datetime, timezone, timedelta
import unittest
from loglens.events import Event
from loglens.correlation import correlate
from loglens.archive import Archive
from loglens.synthetic import generate

def event(i, second, kind="auth_failure", actor="demo-1", host="lab-0", ip="192.0.2.1"):
    ts = datetime(2026,1,1,tzinfo=timezone.utc) + timedelta(seconds=second)
    return Event(1,f"e-{i:04d}",ts.isoformat(),host,ip,actor,kind)

class CorrelationTests(unittest.TestCase):
    def test_threshold_crossing(self):
        items = [event(i,i*10) for i in range(6)]
        findings = list(correlate(items,3,120))
        self.assertEqual(len(findings),1)
        self.assertEqual(findings[0].evidence_ids,("e-0000","e-0001","e-0002"))
        self.assertEqual(findings[0].rule,"repeated_auth_failure")

    def test_window_inclusive_boundary(self):
        self.assertEqual(len(list(correlate([event(0,0),event(1,60)],2,60))),1)
        self.assertEqual(len(list(correlate([event(0,0),event(1,61)],2,60))),0)

    def test_groups_do_not_mix(self):
        entries = [event(0,0),event(1,1,actor="demo-2"),event(2,2,host="lab-1"),event(3,3,ip="192.0.2.2")]
        self.assertEqual(list(correlate(entries,2)),[])

    def test_success_after_burst(self):
        entries = [event(0,0),event(1,10),event(2,20,"auth_success"),event(3,30)]
        findings = list(correlate(entries,2))
        self.assertEqual([f.rule for f in findings],["repeated_auth_failure","success_after_failures"])
        self.assertEqual(findings[-1].evidence_ids,("e-0000","e-0001","e-0002"))

    def test_success_resets_subthreshold(self):
        entries = [event(0,0),event(1,1,"auth_success"),event(2,2)]
        self.assertEqual(list(correlate(entries,2)),[])

    def test_separate_bursts(self):
        entries = [event(0,0),event(1,1),event(2,100),event(3,101)]
        self.assertEqual(len(list(correlate(entries,2,10))),2)

    def test_non_auth_ignored(self):
        self.assertEqual(list(correlate([event(0,0),event(1,1,"file_access")],2)),[])

    def test_invalid_order_and_parameters(self):
        for items in ([event(1,1),event(0,0)],[event(0,0),event(0,0)]):
            with self.assertRaises(ValueError):
                list(correlate(items))
        for threshold,seconds in ((1,120),(2,0),(True,120),(2,3601)):
            with self.assertRaises(ValueError):
                list(correlate([],threshold,seconds))

    def test_archive_integration(self):
        with Archive(":memory:") as archive:
            archive.store(generate(100))
            findings = list(correlate(archive.events()))
            self.assertEqual(len(findings),5)
            self.assertTrue(all(len(f.evidence_ids)==4 for f in findings))
            self.assertEqual(findings,list(correlate(archive.events())))
