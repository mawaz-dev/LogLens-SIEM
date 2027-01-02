import unittest
from loglens.rules import validate_rule, evaluate_rules

class RuleTests(unittest.TestCase):
    def test_valid_rule_and_deterministic_evidence(self):
        rule=validate_rule({"rule_id":"auth-burst","field":"kind","operator":"equals","value":"auth_failure","minimum_count":2})
        events=[{"event_id":"b","kind":"auth_failure"},{"event_id":"a","kind":"auth_failure"}]
        self.assertEqual(evaluate_rules(events,[rule])[0]["evidence_ids"],["a","b"])
    def test_unknown_fields_rejected(self):
        with self.assertRaises(ValueError):
            validate_rule({"rule_id":"x","field":"kind","operator":"equals","value":"auth_failure","command":"run"})
    def test_bounds_rejected(self):
        with self.assertRaises(ValueError):
            validate_rule({"rule_id":"x","field":"kind","operator":"equals","value":"auth_failure","window_seconds":0})
if __name__ == "__main__": unittest.main()
