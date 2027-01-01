import unittest
from dataclasses import replace
from loglens.events import Event, canonical_timestamp
from loglens.synthetic import generate

class EventTests(unittest.TestCase):
    def setUp(self):
        self.event = next(generate(1))

    def test_roundtrip(self):
        self.assertEqual(Event.from_dict(self.event.to_dict()), self.event)

    def test_version(self):
        for value in (True, 2, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                replace(self.event, version=value)

    def test_strict_fields(self):
        with self.assertRaises(ValueError):
            Event.from_dict({**self.event.to_dict(), "password": "fictional"})
        with self.assertRaises(ValueError):
            Event.from_dict({})

    def test_naive_time(self):
        with self.assertRaises(ValueError):
            replace(self.event, timestamp="2026-01-01T00:00:00")

    def test_timezone_canonicalized(self):
        self.assertEqual(canonical_timestamp("2026-01-01T03:00:00+03:00"),
                         "2026-01-01T00:00:00.000000Z")

    def test_invalid_timestamp(self):
        for value in ("2026-02-30T00:00:00Z", "not-a-date", 12):
            with self.subTest(value=value), self.assertRaises(ValueError):
                replace(self.event, timestamp=value)

    def test_bad_ip(self):
        for ip in ("999.1.1.1", "fe80::1%eth0", 123):
            with self.subTest(ip=ip), self.assertRaises(ValueError):
                replace(self.event, source_ip=ip)

    def test_ipv6(self):
        self.assertEqual(replace(self.event, source_ip="2001:0db8::1").source_ip, "2001:db8::1")

    def test_invalid_identifier(self):
        for field in ("actor", "host", "event_id"):
            for value in ("", "bad\nname", "x"*65):
                with self.subTest(field=field,value=value), self.assertRaises(ValueError):
                    replace(self.event, **{field: value})

    def test_unknown_kind(self):
        with self.assertRaises(ValueError):
            replace(self.event, kind="unknown")

    def test_synthetic_determinism(self):
        a = list(generate(100, 42))
        self.assertEqual(a, list(generate(100, 42)))
        self.assertNotEqual(a, list(generate(100, 43)))
        self.assertEqual(len({e.event_id for e in a}), 100)
        self.assertTrue(all(e.source_ip.startswith(("192.0.2.", "198.51.100.")) for e in a))
        self.assertEqual([e.timestamp for e in a], sorted(e.timestamp for e in a))

    def test_count_bounds(self):
        for n in (-1, 100001, True):
            with self.subTest(n=n), self.assertRaises(ValueError):
                list(generate(n))
        self.assertEqual(list(generate(0)), [])
