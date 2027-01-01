import itertools,unittest
from fractions import Fraction
from statistics import median
from coupled_scorecards import audit

class CoupledScorecards(unittest.TestCase):
    def test_common_offset_and_policy_difference(self):
        p=[[[7,6,5]]*3,[[5,4,3]]*3];r=audit(p)
        self.assertEqual(r['whole_scorecard']['either_arm_bounds'],['2','2']);self.assertEqual(r['whole_block']['either_arm_cutoff'],'always_crosses');self.assertEqual(r['independent_slot_intervals']['either_arm_bounds'],['0','4'])
        p=[[[6,4,4]]*2,[[4,6,4]]*2];r=audit(p)
        self.assertEqual(r['whole_scorecard']['crossing_selections'],2);self.assertEqual(r['whole_block']['crossing_selections'],2);self.assertEqual(r['whole_block']['feasible_selections'],4);self.assertEqual(r['whole_block']['either_arm_bounds'],['1','2'])
    def test_exhaustive_binary_two_judge_two_blocks(self):
        for values in itertools.product(range(2),repeat=12):
            cards=[[list(values[6*j+3*b:6*j+3*b+3]) for b in range(2)] for j in range(2)]
            r=audit(cards,1,1)
            for policy,choices in [('whole_scorecard',[(0,0),(1,1)]),('whole_block',[(0,0),(0,1),(1,0),(1,1)])]:
                observed=[]
                for ids in choices:
                    # Independent direct median calculation with statistics.median.
                    cols=list(zip(cards[ids[0]][0],cards[ids[1]][1]));m=list(map(median,cols));observed.append(Fraction(max(m[0]-m[2],m[1]-m[2])))
                self.assertEqual(r[policy]['either_arm_bounds'],[str(min(observed)),str(max(observed))]);self.assertEqual(r[policy]['crossing_selections'],sum(v>=1 for v in observed))
            lo,hi=map(Fraction,r['independent_slot_intervals']['either_arm_bounds']);a,b=map(Fraction,r['whole_block']['either_arm_bounds']);self.assertLessEqual(lo,a);self.assertGreaterEqual(hi,b)
    def test_refuses_missing_or_misaligned(self):
        for cards in ([],[[[1,2,None]]],[[[1,2,3]],[[1,2,3],[2,3,4]]],[[[True,2,3]]]):
            with self.assertRaises(ValueError):audit(cards)

    def test_weighted_duplicate_scorecards_oracle(self):
        import random
        from benchmark_coupled_scorecards import exhaustive
        rng=random.Random(27)
        for j in (2,3,4,6):
            for n in (1,2,3,5):
                for k in range(4):
                    pool=[[[rng.randrange(9) for _ in range(3)] for _ in range(n)] for _ in range(max(1,j//2))]
                    cards=[pool[i%len(pool)] for i in range(j)]
                    actual=audit(cards)
                    for name,reference in exhaustive(cards,2).items():self.assertEqual(actual[name],reference)
