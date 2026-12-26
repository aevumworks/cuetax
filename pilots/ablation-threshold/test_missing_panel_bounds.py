from fractions import Fraction as F
from itertools import product
from statistics import median
import unittest
from missing_panel_bounds import bounds
from blocked_audit import audit


class MissingPanelTests(unittest.TestCase):
    def test_all_two_block_score_patterns_against_native_enumeration(self):
        completed=0
        for pattern in product((0,1,2,None),repeat=6):
            panel=[list(pattern[:3]),list(pattern[3:])]
            report=bounds(panel,threshold=1,score_max=2)
            unknown=[i for i,x in enumerate(pattern) if x is None]
            diffs=[[],[]];means=[[],[]];largest=[]
            for fill in product(range(3),repeat=len(unknown)):
                full=list(pattern)
                for i,x in zip(unknown,fill):full[i]=x
                scores=list(zip(full[:3],full[3:]))
                values=[F(median(scores[i]))-F(median(scores[2])) for i in (0,1)]
                for i in (0,1):
                    diffs[i].append(values[i])
                    means[i].append(F(sum(scores[i])-sum(scores[2]),2))
                largest.append(max(values));completed+=1
            for i,arm in enumerate(("A-C","B-C")):
                row=report["contrasts"][arm]
                self.assertEqual(list(map(F,row["difference_of_arm_medians"])),[min(diffs[i]),max(diffs[i])])
                self.assertEqual(list(map(F,row["paired_mean_difference"])),[min(means[i]),max(means[i])])
            self.assertEqual(list(map(F,report["max_median_difference"])),[min(largest),max(largest)])
            self.assertEqual(report["either_arm_median_cutoff"],
                             "always_crosses" if min(largest)>=1 else "never_crosses" if max(largest)<1 else "undetermined")
        self.assertEqual(completed,46656)

    def test_illustrative_missing_score_and_complete_consistency(self):
        r=bounds([[7,7,4],[7,6,4],[7,None,5]])
        self.assertEqual(r["contrasts"]["B-C"]["paired_mean_difference"],["0","8/3"])
        self.assertEqual(r["contrasts"]["B-C"]["difference_of_arm_medians"],["2","3"])
        self.assertEqual(r["contrasts"]["B-C"]["median_cutoff"],"always_crosses")
        self.assertFalse(r["complete_panel"])
        self.assertEqual(r["inference"],"not_computed")
        panel=[[8,6,4],[5,7,3],[4,6,2]]
        actual=bounds(panel)
        expected=audit(panel)
        arms=[arm[0] for arm,row in actual["contrasts"].items() if row["median_cutoff"]=="always_crosses"]
        self.assertEqual(arms,expected["arms_crossing_practical_cutoff"])

    def test_unavailable_not_zero_and_invalid_inputs(self):
        r=bounds([[None,None,5]])
        self.assertEqual(r["either_arm_median_cutoff"],"undetermined")
        self.assertEqual(r["max_median_difference"],["-5","3"])
        for value in ([],[[1,2]],[[1,True,0]],[[1,9,0]],[[1,"2",0]]):
            with self.assertRaises(ValueError):bounds(value)
