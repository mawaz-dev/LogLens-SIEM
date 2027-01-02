import unittest
from loglens.evaluation import binary_metrics,evaluate_cases
class EvaluationTests(unittest.TestCase):
    def test_metrics(self):
        m=binary_metrics({"a","b"},{"a","c"})
        self.assertEqual((m["true_positive"],m["false_positive"],m["false_negative"]),(1,1,1))
        self.assertEqual(m["precision"],0.5);self.assertEqual(m["recall"],0.5)
    def test_empty_denominators(self): self.assertIsNone(binary_metrics(set(),set())["precision"])
    def test_aggregate(self):
        r=evaluate_cases([{"expected":["a"],"detected":["a","b"]}])
        self.assertEqual(r["case_count"],1);self.assertEqual(r["false_positive"],1)
if __name__=="__main__":unittest.main()
