import unittest

from loglens.health import archive_health


class FakeArchive:
    def count(self):
        return 12

    def integrity(self):
        return "ok"

    def events(self, limit=5):
        return [{"event_id": str(i)} for i in range(limit)]


class BrokenArchive:
    def count(self):
        raise RuntimeError("database unavailable")


class HealthTests(unittest.TestCase):
    def test_reports_healthy_archive(self):
        result = archive_health(FakeArchive(), 2)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["event_count"], 12)
        self.assertEqual(len(result["recent_events"]), 2)

    def test_reports_failure_without_leaking_exception_text(self):
        result = archive_health(BrokenArchive())
        self.assertEqual(result["status"], "error")
        self.assertNotIn("database unavailable", str(result))

    def test_bounds_recent_limit(self):
        with self.assertRaises(ValueError):
            archive_health(FakeArchive(), 101)


if __name__ == "__main__":
    unittest.main()
