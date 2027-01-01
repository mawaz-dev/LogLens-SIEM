import io
import json
import unittest
from loglens.ingest import IngestStats, normalize, parse_line
from loglens.synthetic import generate

EVENT = next(generate(1))
JSON_LINE = json.dumps(EVENT.to_dict()).encode()
SYSLOG = "<34>1 2026-01-01T00:00:00Z lab-0 loglens - sim-42-000000 - actor=demo-1 source_ip=198.51.100.10 kind=auth_failure"

class IngestTests(unittest.TestCase):
    def test_json(self):
        self.assertEqual(parse_line(JSON_LINE.decode()), EVENT)

    def test_syslog(self):
        self.assertEqual(parse_line(SYSLOG), EVENT)

    def test_bad_priority(self):
        with self.assertRaises(ValueError):
            parse_line(SYSLOG.replace("<34>", "<192>"))

    def test_format_mismatch(self):
        for text, fmt in ((SYSLOG, "jsonl"), (JSON_LINE.decode(), "syslog")):
            with self.assertRaises(ValueError):
                parse_line(text, fmt)

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            parse_line(JSON_LINE.decode().replace('"version": 1', '"version": 1, "version": 1'))

    def test_mixed_accounting(self):
        stats = IngestStats()
        data = b"\n".join([JSON_LINE, SYSLOG.encode(), b"{{", b"\xff", b"", b"x"*9000, JSON_LINE])
        events = list(normalize(io.BytesIO(data), stats))
        self.assertEqual(events, [EVENT]*3)
        self.assertEqual(stats.report(), {"accepted":3, "rejected":4,
            "reason_counts":{"empty_line":1,"invalid_record":1,"invalid_utf8":1,"line_too_long":1}})

    def test_long_line_drains(self):
        stats = IngestStats()
        data = b"x"*50_000 + b"\n" + JSON_LINE + b"\r\n"
        self.assertEqual(list(normalize(io.BytesIO(data), stats)), [EVENT])
        self.assertEqual(stats.rejected["line_too_long"], 1)

    def test_exact_limit_and_crlf(self):
        stats = IngestStats()
        self.assertEqual(list(normalize(io.BytesIO(JSON_LINE + b"\r\n"),stats,max_line=len(JSON_LINE))),[EVENT])
        self.assertEqual(stats.report()["rejected"],0)

    def test_empty_stream(self):
        stats = IngestStats()
        self.assertEqual(list(normalize(io.BytesIO(b""), stats)), [])
        self.assertEqual(stats.report()["accepted"], 0)

    def test_bad_parameters(self):
        with self.assertRaises(ValueError):
            list(normalize(io.BytesIO(b""), IngestStats(), max_line=0))
        with self.assertRaises(ValueError):
            list(normalize(io.BytesIO(b""), IngestStats(), format="unknown"))
