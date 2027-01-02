import json
import unittest
from loglens.report import build_report

class ReportTests(unittest.TestCase):
    def test_versioned_stable_report(self):
        a = build_report({"alerts": 2, "events": 10}, ["evt-1"])
        b = build_report({"events": 10, "alerts": 2}, ["evt-1"])
        self.assertEqual(a, b)
        self.assertEqual(json.loads(a)["schema_version"], 1)
    def test_evidence_bound(self):
        with self.assertRaises(ValueError): build_report({}, ["a", "b"], evidence_limit=1)
    def test_invalid_id(self):
        with self.assertRaises(ValueError): build_report({}, [""])
    def test_boolean_limit(self):
        with self.assertRaises(ValueError): build_report({}, [], evidence_limit=True)

if __name__ == "__main__": unittest.main()
