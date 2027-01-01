from dataclasses import replace
import tempfile
import unittest
from pathlib import Path
from loglens.archive import Archive, StoreStats
from loglens.synthetic import generate

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.archive = Archive(":memory:")
        self.addCleanup(self.archive.close)
        self.events = list(generate(20))

    def test_store_and_order(self):
        self.assertEqual(self.archive.store(reversed(self.events)), StoreStats(inserted=20))
        self.assertEqual(list(self.archive.events()), self.events)

    def test_idempotence(self):
        self.archive.store(self.events)
        self.assertEqual(self.archive.store(self.events), StoreStats(duplicate=20))
        self.assertEqual(self.archive.count(),20)

    def test_conflict(self):
        event = self.events[0]
        self.archive.store([event])
        self.assertEqual(self.archive.store([replace(event, actor="other")]), StoreStats(conflict=1))
        self.assertEqual(list(self.archive.events()), [event])

    def test_bounds(self):
        self.archive.store(self.events)
        self.assertEqual(list(self.archive.events(start=self.events[2].timestamp,end=self.events[6].timestamp)),self.events[2:6])

    def test_filters(self):
        self.archive.store(self.events)
        expected = [e for e in self.events if e.actor == "demo-1" and e.host == "lab-0"]
        self.assertEqual(list(self.archive.events(actor="demo-1",host="lab-0")),expected)
        self.assertEqual(list(self.archive.events(limit=2)), self.events[:2])

    def test_invalid_query(self):
        for kwargs in ({"limit":True},{"limit":0},{"actor":"bad' OR 1=1"},{"start":"bad"},
                       {"start":self.events[1].timestamp,"end":self.events[0].timestamp}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                list(self.archive.events(**kwargs))

    def test_atomic_rollback(self):
        def broken():
            yield self.events[0]
            raise RuntimeError("source failed")
        with self.assertRaises(RuntimeError):
            self.archive.store(broken())
        self.assertEqual(self.archive.count(),0)

    def test_reject_unvalidated(self):
        with self.assertRaises(TypeError):
            self.archive.store([self.events[0], {}])
        self.assertEqual(self.archive.count(),0)

    def test_integrity_and_indexes(self):
        self.archive.store(self.events)
        self.assertTrue(self.archive.integrity())
        indexes = {r[1] for r in self.archive.connection.execute("PRAGMA index_list(events)")}
        self.assertTrue({"events_time","events_actor_time","events_host_time"} <= indexes)

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder)/"test.sqlite")
            with Archive(path) as archive:
                archive.store(self.events)
            with Archive(path) as archive:
                self.assertEqual(list(archive.events()),self.events)
                self.assertTrue(archive.integrity())
