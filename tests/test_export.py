import json
import unittest

from loglens.export import export_jsonl, redact


class ExportTests(unittest.TestCase):
    def test_redacts_nested_sensitive_keys_without_mutation(self):
        source = {"actor": "demo", "details": {"token": "abc"}}
        result = redact(source)
        self.assertEqual(result["details"]["token"], "[REDACTED]")
        self.assertEqual(source["details"]["token"], "abc")

    def test_export_is_stable_jsonl(self):
        output = export_jsonl([{"z": 1, "actor": "demo"}])
        self.assertEqual(json.loads(output), {"actor": "demo", "z": 1})
        self.assertTrue(output.endswith("\n"))

    def test_limit_is_enforced(self):
        with self.assertRaises(ValueError):
            export_jsonl([{"a": 1}, {"a": 2}], limit=1)

    def test_rejects_non_objects(self):
        with self.assertRaises(ValueError):
            export_jsonl([["not", "an", "object"]])


if __name__ == "__main__":
    unittest.main()
