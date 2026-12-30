"""Exact global randomization test for independently randomized A/B/C blocks."""
import argparse
from collections import Counter
import itertools
import json
from math import gcd
from fractions import Fraction


def twice_median(values):
    ordered = sorted(values)
    n = len(ordered)
    return ordered[(n - 1) // 2] + ordered[n // 2]


def statistic(blocks):
    return max(sum(a - c for a, _, c in blocks),
               sum(b - c for _, b, c in blocks))


def _packed_counts(steps, observed, total):
    """Exact bounded 2-D coefficient array via integer shift/add."""
    bounds = [(min(a for a,b in step), max(a for a,b in step),
               min(b for a,b in step), max(b for a,b in step)) for step in steps]
    min_a = sum(box[0] for box in bounds)
    min_b = sum(box[2] for box in bounds)
    # All possible shifted coordinates lie on an exact integer lattice.
    # Divide by the common step to avoid scanning empty rows on tied or
    # uniformly spaced score panels. A constant axis has scale one.
    xscale = gcd(*(a-box[0] for step,box in zip(steps,bounds) for a,b in step)) or 1
    yscale = gcd(*(b-box[2] for step,box in zip(steps,bounds) for a,b in step)) or 1
    width = 1 + sum((box[1]-box[0])//xscale for box in bounds)
    height = 1 + sum((box[3]-box[2])//yscale for box in bounds)
    # Each assignment coefficient is at most total, and the stride is
    # wider than every partial x range. Neither rank nor coefficient
    # carry can alias a neighboring state.
    byte_width = (total.bit_length()+7)//8
    bit_width = 8*byte_width
    packed = 1
    for step,box in zip(steps,bounds):
        packed = sum((packed << (((a-box[0])//xscale+width*((b-box[2])//yscale))*bit_width))*m
                     for (a,b),m in step.items())
    raw = packed.to_bytes(width*height*byte_width,"little")
    counted = exceed = 0
    for y in range(height):
        for x in range(width):
            i = (y*width+x)*byte_width
            count = int.from_bytes(raw[i:i+byte_width],"little")
            counted += count
            if max(min_a+x*xscale,min_b+y*yscale) >= observed:
                exceed += count
    return counted, exceed


def audit(blocks, threshold=2):
    """Rows are observed scores in A, B, C order, one occurrence of each arm.

    Assumes each block assigned distinct sessions to its three labels uniformly
    and independently, under a sharp null of no treatment effect.
    The global max-of-sum contrasts is one predeclared statistic. It is not
    an arm-specific test, an equivalence test, or a prospective power estimate.
    """
    if not isinstance(blocks, (list, tuple)) or not 1 <= len(blocks) <= 24:
        raise ValueError("provide one to 24 randomized triplets")
    for row in blocks:
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            raise ValueError("every block needs exactly three A/B/C scores")
        if any(type(x) is not int or not 0 <= x <= 8 for x in row):
            raise ValueError("scores must be integers in the declared 0–8 rubric")
    if type(threshold) is not int or not 1 <= threshold <= 8:
        raise ValueError("threshold must be an integer from 1 to 8")

    observed = statistic(blocks)
    total = 6 ** len(blocks)
    # Convolve integer contrast pairs, retaining all six labeled
    # permutations per block even when their scores coincide.
    steps = [Counter((a-c,b-c) for a,b,c in itertools.permutations(row)) for row in blocks]
    if len(blocks) >= 7:
        counted, exceedances = _packed_counts(steps,observed,total)
    else:
        states = {(0,0):1}
        for step in steps:
            nxt = Counter()
            for (a,b), count in states.items():
                for (x,y), multiplicity in step.items():
                    nxt[a+x,b+y] += count*multiplicity
            states = nxt
        counted = sum(states.values())
        exceedances = sum(count for (a,b),count in states.items() if max(a,b)>=observed)
    if counted != total:
        raise RuntimeError("assignment accounting mismatch")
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


def wire_report(report):
    """Exact JSON counts even for binary64 consumers."""
    if report["assignments"] <= 2**53-1:
        return report
    return {**report, "assignments": str(report["assignments"]),
            "at_least_observed": str(report["at_least_observed"]),
            "count_encoding": "decimal_string"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("blocks", help="JSON array of observed A/B/C score triplets")
    p.add_argument("--threshold", type=int, default=2)
    args = p.parse_args()
    try:
        report = audit(json.loads(args.blocks), args.threshold)
    except (ValueError, TypeError) as exc:
        p.error(str(exc))
    print(json.dumps(wire_report(report), indent=2))


if __name__ == "__main__":
    main()
