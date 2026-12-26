from fractions import Fraction as F
from itertools import product
from statistics import median
import unittest

from missing_panel_bounds import bounds
from score_interval_bounds import sensitivity


class IntervalBoundsTests(unittest.TestCase):
    def test_exhaustive_independent_intervals_against_enumeration(self):
        intervals = ([0, 0], [0, 1], [1, 1])
        completed = 0
        for cells in product(intervals, repeat=6):
            panel = [list(cells[:3]), list(cells[3:])]
            report = sensitivity(panel, threshold=1, score_max=1)
            contrasts = [[], []]
            maxes = []
            for outcomes in product(*(range(a, b+1) for a, b in cells)):
                cols = list(zip(outcomes[:3], outcomes[3:]))
                diffs = [F(median(cols[i]))-F(median(cols[2])) for i in (0,1)]
                for i, val in enumerate(diffs):
                    contrasts[i].append(val)
                maxes.append(max(diffs))
                completed += 1
            for arm, values in zip("AB", contrasts):
                self.assertEqual(list(map(F, report["contrasts"][arm+"-C"]["difference_of_arm_medians"])),
                                 [min(values), max(values)])
            self.assertEqual(list(map(F,report["max_median_difference"])), [min(maxes),max(maxes)])
            state = "always_crosses" if min(maxes)>=1 else "never_crosses" if max(maxes)<1 else "undetermined"
            self.assertEqual(report["either_arm_median_cutoff"], state)
        self.assertEqual(completed, 4096)

    def test_exact_and_missing_compatibility_and_graded_interval(self):
        panel = [[7, 7, 4], [7, 6, 4], [7, None, 5]]
        self.assertEqual(sensitivity(panel)["max_median_difference"], bounds(panel)["max_median_difference"])
        result = sensitivity([[[5,7], 5, [3,5]], [[5,7], 5, [3,5]], [[5,7], 5, [3,5]]])
        self.assertEqual(result["contrasts"]["A-C"]["difference_of_arm_medians"], ["0","4"])
        self.assertEqual(result["either_arm_median_cutoff"], "undetermined")
        self.assertEqual(result["inference"], "not_computed")
        for bad in ([[[4,3], 2, 5]], [[True, 2, 5]], [[[0,9], 2, 5]], [[["2",3],2,5]]):
            with self.assertRaises(ValueError):
                sensitivity(bad)
