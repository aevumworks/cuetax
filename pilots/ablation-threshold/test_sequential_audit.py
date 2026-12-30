import itertools,unittest
from fractions import Fraction
from sequential_audit import audit
from blocked_audit import statistic


class SequentialAuditTests(unittest.TestCase):
    def test_independent_full_prefix_enumeration(self):
        pools=[[0,0,1],[0,1,2],[1,1,1]]
        for blocks in itertools.product(pools,repeat=3):
            blocks=list(blocks);looks=[2,3];alpha=Fraction(1,5)
            paths=list(itertools.product(*(itertools.permutations(row) for row in blocks)))
            ref={n:[statistic(rows[:n]) for rows in itertools.product(*(itertools.permutations(row) for row in blocks[:n]))] for n in looks}
            naive=split=final=0
            for path in paths:
                ps=[Fraction(sum(v>=statistic(path[:n]) for v in ref[n]),len(ref[n])) for n in looks]
                naive+=any(p<=alpha for p in ps)
                split+=any(p<=alpha/len(looks) for p in ps)
                final+=ps[-1]<=alpha
            r=audit(blocks,looks,alpha)
            self.assertEqual((r["naive_any"]["count"],r["equal_alpha_split"]["count"],r["fixed_final"]["count"]),(naive,split,final))
            self.assertEqual(sum(r["first_naive_crossing"].values()),naive)

    def test_six_block_calibration(self):
        r=audit([[0,4,8]]*6,[3,4,5,6])
        self.assertEqual(r["assignments"],46656)
        self.assertEqual(r["fixed_final"]["count"],1172)
        self.assertEqual(r["naive_any"]["count"],3050)
        self.assertEqual(r["equal_alpha_split"]["count"],872)
        self.assertGreater(Fraction(r["naive_any"]["probability"]),Fraction(1,20))
        self.assertLessEqual(Fraction(r["equal_alpha_split"]["probability"]),Fraction(1,20))

    def test_single_look_ties_and_invalid(self):
        r=audit([[8,8,8]]*3,[3])
        self.assertEqual(r["fixed_final"],r["naive_any"])
        self.assertEqual(r["fixed_final"],r["equal_alpha_split"])
        self.assertEqual(r["fixed_final"]["count"],0)
        for looks in ([2], [3,2,3],[0,3],[True,3]):
            with self.assertRaises(ValueError):audit([[0,1,2]]*3,looks)
