"""Exact practical median-cutoff sensitivity to independently bounded scores."""
import argparse
import json

from missing_panel_bounds import median


def interval(value, maximum):
    if value is None:
        return 0, maximum
    if type(value) is int and 0 <= value <= maximum:
        return value, value
    if (isinstance(value, list) and len(value) == 2
            and all(type(x) is int for x in value)
            and 0 <= value[0] <= value[1] <= maximum):
        return tuple(value)
    raise ValueError("expected integer, inclusive [low,high], or null")


def sensitivity(blocks, threshold=2, score_max=8):
    if type(score_max) is not int or not 1 <= score_max <= 8:
        raise ValueError("score_max must be an integer from 1 to 8")
    if type(threshold) is not int or not 1 <= threshold <= score_max:
        raise ValueError("threshold outside rubric")
    if (not isinstance(blocks, list) or not 1 <= len(blocks) <= 6
            or any(not isinstance(row, list) or len(row) != 3 for row in blocks)):
        raise ValueError("provide all 1–6 A/B/C blocks")
    values = [[interval(value, score_max) for value in row] for row in blocks]
    lo = [median([row[i][0] for row in values]) for i in range(3)]
    hi = [median([row[i][1] for row in values]) for i in range(3)]
    def decision(a, b):
        return "always_crosses" if a >= threshold else "never_crosses" if b < threshold else "undetermined"
    contrasts = [(lo[i] - hi[2], hi[i] - lo[2]) for i in (0, 1)]
    largest = max(pair[0] for pair in contrasts), max(pair[1] for pair in contrasts)
    return {"declared_blocks": len(blocks), "score_range": [0, score_max], "threshold": threshold,
            "arm_median_bounds": {arm: [str(lo[i]), str(hi[i])] for i, arm in enumerate("ABC")},
            "contrasts": {arm+"-C": {"difference_of_arm_medians": [str(a), str(b)],
                                    "median_cutoff": decision(a, b)}
                          for arm, (a, b) in zip("AB", contrasts)},
            "max_median_difference": list(map(str, largest)),
            "either_arm_median_cutoff": decision(*largest),
            "uncertain_slots": sum(a != b for row in values for a, b in row),
            "assumption": "independent_inclusive_score_intervals",
            "inference": "not_computed"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("blocks", help="JSON A/B/C score triplets; integers, [low,high], or null")
    p.add_argument("--threshold", type=int, default=2)
    p.add_argument("--score-max", type=int, default=8)
    a = p.parse_args()
    try:
        result = sensitivity(json.loads(a.blocks), a.threshold, a.score_max)
    except (ValueError, TypeError, RecursionError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
