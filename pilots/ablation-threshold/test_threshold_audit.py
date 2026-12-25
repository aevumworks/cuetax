from itertools import permutations
import math
import unittest
from fractions import Fraction
from statistics import median

from threshold_audit import audit


class ThresholdAuditTests(unittest.TestCase):
    def test_wide_pool(self):
        result = audit(list(range(9)), 2)
        self.assertEqual(result["assignments"], 1680)
        self.assertEqual(result["threshold_hit_counts"],
                         {"A_minus_C": 616, "B_minus_C": 616, "both": 336, "either": 896})
        self.assertEqual(result["assignment_fractions"]["either"], "8/15")

    def test_narrow_pool_and_ceiling(self):
        self.assertEqual(audit([4,4,5,5,5,6,6,6,7], 2)["threshold_hit_counts"]["either"], 140)
        self.assertEqual(audit([8]*6, 2)["threshold_hit_counts"]["either"], 0)

    def test_independent_full_permutations_small_pool(self):
        for scores in ([0, 1, 2, 3, 4, 5], [0, 0, 0, 2, 2, 2]):
            hits = 0
            for perm in permutations(range(6)):
                a = median([scores[i] for i in perm[:2]])
                b = median([scores[i] for i in perm[2:4]])
                c = median([scores[i] for i in perm[4:]])
                hits += max(a-c, b-c) >= 2
            result = audit(scores, 2)
            self.assertEqual(Fraction(hits, math.factorial(6)),
                             Fraction(result["threshold_hit_counts"]["either"], result["assignments"]))

    def test_threshold_monotonic_and_pool_order(self):
        scores = list(range(9))
        self.assertEqual(audit(scores, 2), audit(scores[::-1], 2))
        hits = [audit(scores, t)["threshold_hit_counts"]["either"] for t in range(1, 10)]
        self.assertEqual(hits, sorted(hits, reverse=True))

    def test_invalid(self):
        for scores, threshold in (([], 2), ([1,2], 2), ([True, 1, 2], 2), ([1,2,3], 0)):
            with self.assertRaises(ValueError):
                audit(scores, threshold)


if __name__ == "__main__":
    unittest.main()
