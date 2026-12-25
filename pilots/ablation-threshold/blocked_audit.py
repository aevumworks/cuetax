"""Exact global randomization test for independently randomized A/B/C blocks."""
import argparse
import itertools
import json
from fractions import Fraction


def twice_median(values):
    ordered = sorted(values)
    n = len(ordered)
    return ordered[(n - 1) // 2] + ordered[n // 2]


def statistic(blocks):
    return max(sum(a - c for a, _, c in blocks),
               sum(b - c for _, b, c in blocks))


def audit(blocks, threshold=2):
    """Rows are observed scores in A, B, C order, one occurrence of each arm.

    Assumes each block assigned distinct sessions to its three labels uniformly
    and independently, under a sharp null of no treatment effect.
    The global max-of-sum contrasts is one predeclared statistic. It is not
    an arm-specific test, an equivalence test, or a prospective power estimate.
    """
    if not isinstance(blocks, (list, tuple)) or not 1 <= len(blocks) <= 6:
        raise ValueError("provide one to six randomized triplets")
    for row in blocks:
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            raise ValueError("every block needs exactly three A/B/C scores")
        if any(type(x) is not int or not 0 <= x <= 8 for x in row):
            raise ValueError("scores must be integers in the declared 0–8 rubric")
    if type(threshold) is not int or not 1 <= threshold <= 8:
        raise ValueError("threshold must be an integer from 1 to 8")

    observed = statistic(blocks)
    total = 6 ** len(blocks)
    # Permute session positions, not distinct score values: ties retain weight.
    permutations = [list(itertools.permutations(row)) for row in blocks]
    exceedances = sum(statistic(candidate) >= observed
                      for candidate in itertools.product(*permutations))
    twice = [twice_median([row[i] for row in blocks]) for i in range(3)]
    practical = [arm for arm, m in zip(("A", "B"), twice[:2])
                 if m - twice[2] >= 2 * threshold]
    p = Fraction(exceedances, total)
    return {
        "blocks": len(blocks),
        "observed_max_sum_contrast": observed,
        "assignments": total,
        "at_least_observed": exceedances,
        "exact_global_p": str(p),
        "global_p_at_most_0_05": p <= Fraction(1, 20),
        "twice_median_scores": dict(zip(("A", "B", "C"), twice)),
        "practical_cutoff": threshold,
        "arms_crossing_practical_cutoff": practical,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("blocks", help="JSON array of observed A/B/C score triplets")
    p.add_argument("--threshold", type=int, default=2)
    args = p.parse_args()
    try:
        report = audit(json.loads(args.blocks), args.threshold)
    except (ValueError, TypeError) as exc:
        p.error(str(exc))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
