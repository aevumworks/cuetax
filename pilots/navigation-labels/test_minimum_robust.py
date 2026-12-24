from itertools import combinations
import json
from pathlib import Path
import unittest

from minimum_robust import (SELECTED, PAIR_WEIGHTS, UPPER_WEIGHTS, full_catalog,
                            prove_lower_bound, report, verify_suite)


class MinimumRobustTests(unittest.TestCase):
    def test_exact_certificate_and_direct_projected_signatures(self):
        r = report()
        # JSON object keys become strings on serialization.
        self.assertEqual(json.loads(json.dumps(r)),
                         json.loads(Path(__file__).with_name("minimum-robust-observed.json").read_text()))
        policies, columns, _ = full_catalog()
        pairs = list(combinations(range(len(policies)), 2))
        self.assertEqual((len(policies), len(columns), len(pairs)), (72,155,2556))
        self.assertEqual(r["minimum_robust_suite_size"], 13)
        sig = list(zip(*(columns[i] for i in SELECTED)))
        for i in range(len(SELECTED)):
            self.assertEqual(len({s[:i]+s[i+1:] for s in sig}), 72)
            reduced = SELECTED[:i]+SELECTED[i+1:]
            self.assertLess(verify_suite(columns,pairs,reduced), 2)
        with self.assertRaises(ValueError):
            prove_lower_bound(columns,pairs,PAIR_WEIGHTS,{})
        with self.assertRaises(ValueError):
            verify_suite(columns,pairs,SELECTED+(SELECTED[0],))
