import itertools
import unittest
from fractions import Fraction

from blocked_audit import audit, wire_report


# Independent reference assigns labels to position indices, sums scores per
# label, then takes the maximum total relative to C.
def reference(blocks):
    labels = list(itertools.permutations(range(3)))
    totals = [sum(row[i] for row in blocks) for i in range(3)]
    observed = max(totals[:2]) - totals[2]
    hits = 0
    for assignment in itertools.product(labels, repeat=len(blocks)):
        sums = [0, 0, 0]
        for row, perm in zip(blocks, assignment):
            for idx, label in enumerate(perm):
                sums[label] += row[idx]
        hits += max(sums[:2]) - sums[2] >= observed
    return hits


class BlockedAuditTests(unittest.TestCase):
    def test_predeclared_controls(self):
        controls = [
            ([(8, 6, 4), (7, 5, 3), (6, 4, 2)], 2, 216),
            ([(8, 6, 4), (7, 5, 3)], 2, 36),
            ([(8, 6, 4), (7, 5, 3), (8, 8, 8)], 12, 216),
            ([(8, 6, 4), (5, 7, 3), (4, 6, 2)], 14, 216),
            ([(8, 8, 8)] * 3, 216, 216),
        ]
        for blocks, hits, total in controls:
            with self.subTest(blocks=blocks):
                result = audit(blocks)
                self.assertEqual(result["at_least_observed"], hits)
                self.assertEqual(result["assignments"], total)
                self.assertEqual(Fraction(result["exact_global_p"]),
                                 Fraction(hits, total))
                self.assertEqual(reference(blocks), hits)

    def test_median_cutoff_not_global_evidence(self):
        result = audit([(8, 6, 4), (5, 7, 3), (4, 6, 2)])
        self.assertEqual(result["arms_crossing_practical_cutoff"], ["A", "B"])
        self.assertFalse(result["global_p_at_most_0_05"])

    def test_all_two_block_pools_on_small_rubric(self):
        triplets = list(itertools.product(range(3), repeat=3))
        smallest = Fraction(1)
        for blocks in itertools.product(triplets, repeat=2):
            result = audit(blocks)
            self.assertEqual(result["at_least_observed"], reference(blocks))
            smallest = min(smallest, Fraction(result["exact_global_p"]))
        self.assertEqual(smallest, Fraction(2, 36))

    def test_ceiling_block_retains_multiplicity(self):
        for blocks in [[(8, 6, 4), (7, 5, 3)], [(1, 2, 3), (6, 4, 2)]]:
            base = audit(blocks)
            flat = audit(blocks + [(8, 8, 8)])
            self.assertEqual(flat["at_least_observed"], 6 * base["at_least_observed"])
            self.assertEqual(flat["assignments"], 6 * base["assignments"])
            self.assertEqual(flat["exact_global_p"], base["exact_global_p"])

    def test_block_offsets_and_arm_swap(self):
        blocks = [(3, 2, 1), (4, 1, 3), (5, 2, 0)]
        shifts = [(a + 1, b + 1, c + 1) for a, b, c in blocks]
        swapped = [(b, a, c) for a, b, c in blocks]
        self.assertEqual(audit(blocks)["exact_global_p"], audit(shifts)["exact_global_p"])
        self.assertEqual(audit(blocks)["exact_global_p"], audit(swapped)["exact_global_p"])

    def test_larger_exact_assignment_counts_and_json_wire(self):
        for n in (7, 12, 24):
            distinct = audit([(8,4,0)]*n)
            self.assertEqual(distinct["assignments"], 6**n)
            self.assertEqual(distinct["at_least_observed"], 2)
            tied = audit([(8,8,0)]*n)
            self.assertEqual(tied["at_least_observed"], 2**n)
            flat = audit([(4,4,4)]*n)
            self.assertEqual(flat["at_least_observed"], 6**n)
            self.assertEqual(flat["exact_global_p"], "1")
        wire = wire_report(distinct)
        self.assertEqual(wire["assignments"], str(6**24))
        self.assertEqual(wire["at_least_observed"], "2")
        self.assertEqual(wire["count_encoding"], "decimal_string")
        self.assertEqual(wire_report(audit([(8,4,0)]*6))["assignments"], 6**6)

    def test_six_block_heterogeneous_full_enumeration(self):
        blocks = [(8,7,0), (6,2,1), (4,4,3), (7,0,2), (2,5,7), (5,8,6)]
        self.assertEqual(audit(blocks)["at_least_observed"], reference(blocks))

    def test_invalid_input(self):
        for blocks in [[], [[1, 2]], [[True, 2, 3]], [[0, 2, 9]],
                       [[1, 2, 3.0]], [[1, 2, 3]] * 25, "bad"]:
            with self.subTest(blocks=blocks), self.assertRaises(ValueError):
                audit(blocks)
        with self.assertRaises(ValueError):
            audit([[1, 2, 3]], threshold=0)


    def test_packed_heterogeneous_and_tied_assignment_counts(self):
        from collections import Counter
        from blocked_audit import _packed_counts,statistic
        import random
        rng=random.Random(428)
        for n in (1,3,7,12,24):
            for case in range(2):
                blocks=[tuple(rng.randrange(9) for _ in range(3)) for _ in range(n)]
                if case:
                    blocks[0]=(8,8,0)
                # Independent per-label totals (rather than contrast coordinates).
                states={(0,0,0):1}
                for row in blocks:
                    nxt=Counter()
                    for a,count in states.items():
                        for b in itertools.permutations(row):
                            nxt[tuple(x+y for x,y in zip(a,b))]+=count
                    states=nxt
                observed=statistic(blocks)
                hits=sum(v for (a,b,c),v in states.items() if max(a,b)-c>=observed)
                steps=[Counter((a-c,b-c) for a,b,c in itertools.permutations(row)) for row in blocks]
                self.assertEqual(_packed_counts(steps,observed,6**n),(6**n,hits))
                self.assertEqual(audit(blocks)["at_least_observed"],hits)
