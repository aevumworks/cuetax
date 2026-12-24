from itertools import combinations
import unittest

from minimum_suite import signatures
from resilience_suite import audit
from score import DATA


class ResilienceTests(unittest.TestCase):
    def test_robust_or_fragile_binary_examples(self):
        r = audit([(0,0), (1,1)], ["a", "b"])
        self.assertTrue(r["tolerates_any_one_missing_test"])
        self.assertEqual(r["minimum_fragile_pairs_by_separating_suite_size"][1]["fragile_pairs"], 1)
        self.assertEqual(r["minimum_fragile_pairs_by_separating_suite_size"][2]["fragile_pairs"], 0)
        r = audit([(0,0), (0,1)], ["a", "b"])
        self.assertFalse(r["tolerates_any_one_missing_test"])
        self.assertEqual(r["full_suite_one_test_loss"]["b"]["classes_lost_if_omitted"], 1)

    def test_duplicate_hypotheses_not_double_counted(self):
        r = audit([(0,0),(0,0),(1,0)], ["a","b"])
        self.assertEqual(r["class_pairs"], 1)

    def test_existing_table_independent_direct_oracle(self):
        rows = set(signatures())
        labels = [name for name, _, _ in DATA["cases"]]
        r = audit(list(rows), labels)
        self.assertEqual(r["class_pairs"], 990)
        self.assertEqual(r["full_suite_fragile_pairs"], 84)
        expected = {}
        for size in range(7, 11):
            counts = []
            for cols in combinations(range(len(labels)), size):
                projections = [tuple(row[i] for i in cols) for row in rows]
                if len(set(projections)) != len(rows):
                    continue
                counts.append(sum(sum(x != y for x,y in zip(a,b)) == 1
                                  for a,b in combinations(projections,2)))
            expected[size] = min(counts)
        self.assertEqual(expected, {7:105, 8:87, 9:84, 10:84})
        self.assertEqual({k:v["fragile_pairs"] for k,v in r["minimum_fragile_pairs_by_separating_suite_size"].items()}, expected)

    def test_invalid_labels_and_shape(self):
        for rows, labels in (([],["x"]),([(0,1)],["x"]),([(0,1)],["x","x"])):
            with self.assertRaises(ValueError):
                audit(rows, labels)
