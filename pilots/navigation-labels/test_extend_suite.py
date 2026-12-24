from collections import defaultdict,Counter
from itertools import combinations
import json
from pathlib import Path
import unittest
from extend_suite import P,Q,search,semantic_key
from minimum_suite import signatures
from score import evaluate,DATA


class ExtensionTests(unittest.TestCase):
    def test_observed_report(self):
        expected=json.loads(Path(__file__).with_name("extension-observed.json").read_text())
        self.assertEqual(json.loads(json.dumps(search())),expected)

    def test_two_new_cases_separate_all_semantic_classes(self):
        result=search()
        baseline=signatures()
        groups=defaultdict(set)
        for s,p in zip(baseline,P):
            groups[s].add(semantic_key(p))
        self.assertEqual(Counter(map(len,groups.values())),{1:36,4:9})
        # One result has only three possible values, so cannot split any
        # group containing four different semantic classes.
        self.assertGreater(max(map(len,groups.values())),3)
        self.assertEqual(len(result["chosen_cases"]),2)
        augmented=[s+tuple(evaluate(p,Q,rows) for rows in result["chosen_cases"])
                   for s,p in zip(baseline,P)]
        self.assertEqual(len(set(augmented)),72)
        for i,j in combinations(range(len(P)),2):
            self.assertEqual(augmented[i]==augmented[j],semantic_key(P[i])==semantic_key(P[j]))

    def test_augmented_minimal_subsets_independent_pair_oracle(self):
        result=search()
        labels=[name for name,_,_ in DATA["cases"]]+["extension 1","extension 2"]
        rows={s+tuple(evaluate(p,Q,case) for case in result["chosen_cases"])
              for s,p in zip(signatures(),P)}
        pairs=list(combinations(rows,2))
        def covers(cols):
            return all(any(a[i]!=b[i] for i in cols) for a,b in pairs)
        self.assertEqual(len(pairs),2556)
        self.assertFalse(any(covers(cols) for cols in combinations(range(12),7)))
        self.assertEqual(result["minimum_augmented_suite_size"],8)
        found={cols for cols in combinations(range(12),8) if covers(cols)}
        expected={tuple(labels.index(label) for label in suite) for suite in result["minimum_augmented_suites"]}
        self.assertEqual(found,expected)


if __name__=="__main__":
    unittest.main()
