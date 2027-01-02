import unittest
from loglens.scenarios import build_scenario

class ScenarioTests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(build_scenario("normal", 9), build_scenario("normal", 9))
    def test_repeated_failures(self):
        rows = build_scenario("repeated_failures")
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(x["kind"] == "auth_failure" for x in rows))
    def test_success_after_failures(self):
        rows = build_scenario("failure_then_success")
        self.assertEqual(rows[-1]["kind"], "auth_success")
    def test_unknown_name(self):
        with self.assertRaises(ValueError): build_scenario("production_attack")

if __name__ == "__main__": unittest.main()
