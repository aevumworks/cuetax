"""Enumerate complete balanced three-arm assignments of a fixed score pool."""
import argparse
from fractions import Fraction
from itertools import combinations
import json
from math import comb


def median2(values):
    """Twice the median, exactly, even for an even-sized arm."""
    ordered = sorted(values)
    n = len(ordered)
    return ordered[(n - 1) // 2] + ordered[n // 2]


def audit(scores, threshold):
    if (not isinstance(scores, (list, tuple)) or len(scores) not in (3, 6, 9, 12)
            or any(type(v) is not int or not 0 <= v <= 1000 for v in scores)
            or type(threshold) is not int or threshold <= 0):
        raise ValueError("use 3, 6, 9 or 12 integer scores in 0..1000 and a positive integer threshold")
    n = len(scores) // 3
    indices = tuple(range(len(scores)))
    total = a_hit = b_hit = both = either = 0
    for a in combinations(indices, n):
        remaining = tuple(i for i in indices if i not in a)
        am = median2([scores[i] for i in a])
        for b in combinations(remaining, n):
            c = tuple(i for i in remaining if i not in b)
            cm = median2([scores[i] for i in c])
            bm = median2([scores[i] for i in b])
            ah = am - cm >= 2 * threshold
            bh = bm - cm >= 2 * threshold
            total += 1
            a_hit += ah
            b_hit += bh
            both += ah and bh
            either += ah or bh
    assert total == comb(3 * n, n) * comb(2 * n, n)
    assert either == a_hit + b_hit - both
    counts = {"A_minus_C": a_hit, "B_minus_C": b_hit,
              "both": both, "either": either}
    return {"per_arm": n, "threshold": threshold, "assignments": total,
            "threshold_hit_counts": counts,
            "assignment_fractions": {k: str(Fraction(v, total)) for k, v in counts.items()},
            "scope": "fixed score pool; complete balanced random assignment under sharp no-effect null"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--threshold", type=int, default=2)
    p.add_argument("scores", nargs="+", type=int)
    a = p.parse_args(argv)
    try:
        result = audit(a.scores, a.threshold)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
