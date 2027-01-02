import unittest
from datetime import datetime, timezone

from loglens.retention import retention_preview


class RetentionTests(unittest.TestCase):
    def test_preview_classifies_without_mutating(self):
        rows = [
            {"event_id": "old", "timestamp": "2026-01-01T00:00:00Z"},
            {"event_id": "new", "timestamp": "2026-12-31T00:00:00Z"},
        ]
        result = retention_preview(rows, datetime(2027, 1, 1, tzinfo=timezone.utc), 30)
        self.assertEqual(result["eligible_event_ids"], ["old"])
        self.assertEqual(len(rows), 2)

    def test_rejects_naive_now(self):
        with self.assertRaises(ValueError):
            retention_preview([], datetime(2027, 1, 1), 30)

    def test_counts_invalid_timestamps(self):
        result = retention_preview([{"event_id": "x", "timestamp": "bad"}],
                                   datetime(2027, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(result["invalid_count"], 1)


if __name__ == "__main__":
    unittest.main()
