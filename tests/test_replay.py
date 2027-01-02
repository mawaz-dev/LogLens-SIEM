import unittest, json
from loglens.replay import replay_bytes
class ReplayTests(unittest.TestCase):
    def test_chronological_and_stable(self):
        data=b'{"event_id":"b","timestamp":"2026-01-02T00:00:00Z"}\n{"event_id":"a","timestamp":"2026-01-01T00:00:00Z"}\n'
        result=replay_bytes(data)
        self.assertEqual(result["event_ids"],["a","b"])
        self.assertEqual(result["sha256"],replay_bytes(data)["sha256"])
    def test_rejects_naive_timestamp(self):
        with self.assertRaises(ValueError):
            replay_bytes(b'{"event_id":"x","timestamp":"2026-01-01T00:00:00"}')
    def test_rejects_oversize(self):
        with self.assertRaises(ValueError): replay_bytes(b"x"*(16*1024*1024+1))
if __name__=="__main__": unittest.main()
