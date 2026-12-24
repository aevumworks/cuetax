from itertools import combinations
import json
from pathlib import Path
import unittest

from minimum_suite import report, separating_sets, signatures
from score import DATA
from clause_audit import MIXED_CASE


class MinimumSuiteTests(unittest.TestCase):
    def test_observed_report(self):
        expected=json.loads(Path(__file__).with_name("minimum-suite-observed.json").read_text())
        self.assertEqual(json.loads(json.dumps(report())),expected)

    def test_pair_separation_and_minimality_independent_oracle(self):
        rows=signatures()
        pairs=list(combinations(set(rows),2))
        self.assertEqual(len(pairs),990)
        def covers(cols):
            return all(any(a[i]!=b[i] for i in cols) for a,b in pairs)
        suites=separating_sets(rows)
        self.assertEqual(len(suites),2)
        self.assertTrue(all(len(cols)==7 and covers(cols) for cols in suites))
        self.assertFalse(any(covers(cols) for cols in combinations(range(10),6)))

    def test_target_separation_independent_oracle(self):
        rows=signatures()
        original=tuple(status for _,_,status in DATA["cases"])
        alternate=tuple("YES" if name==MIXED_CASE else status for name,_,status in DATA["cases"])
        for target,k in [(original,4),(alternate,5)]:
            competitors=[r for r in rows if r!=target]
            def covers(cols):
                return all(any(target[i]!=r[i] for i in cols) for r in competitors)
            suites=separating_sets(rows,target)
            self.assertEqual(len(suites),1)
            self.assertTrue(all(len(cols)==k and covers(cols) for cols in suites))
            self.assertFalse(any(covers(cols) for cols in combinations(range(10),k-1)))

    def test_unidentifiable_target_and_equivalent_classes(self):
        rows=[("A","B"),("A","B"),("C","B")]
        self.assertIsNone(separating_sets(rows,("A","B")))
        self.assertIsNone(separating_sets(rows,("D","B")))
        self.assertEqual(separating_sets(rows),[(0,)])
        self.assertEqual(separating_sets([("A",),("A",)]),[()])

    def test_invalid_and_budget(self):
        for rows in ([],[()],[(1,),(2,3)],[tuple(range(17))]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):
                separating_sets(rows)


if __name__=="__main__":
    unittest.main()
