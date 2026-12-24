"""Audit whether a separating test suite survives one unavailable test."""

from collections import Counter
from itertools import combinations
import json

from minimum_suite import signatures
from score import DATA


def audit(rows, labels):
    if not rows or not labels or len(labels) > 16 or any(len(r) != len(labels) for r in rows):
        raise ValueError("expected a nonempty signature table with at most 16 columns")
    if len(set(labels)) != len(labels):
        raise ValueError("test labels must be distinct")
    # Equal full signatures are indistinguishable in this finite rubric.
    # Count pairs of observable classes, not repeated policy encodings.
    classes = set(rows)
    masks = Counter(
        sum(1 << i for i, (x, y) in enumerate(zip(a, b)) if x != y)
        for a, b in combinations(classes, 2)
    )
    width = len(labels)
    full = (1 << width) - 1
    frontier = {}
    for suite in range(full + 1):
        available = Counter()
        for mask, count in masks.items():
            available[(mask & suite).bit_count()] += count
        if available[0]:
            continue
        size = suite.bit_count()
        fragile = available[1]
        current = frontier.get(size)
        names = [labels[i] for i in range(width) if suite & (1 << i)]
        if current is None or fragile < current["fragile_pairs"]:
            frontier[size] = {"fragile_pairs": fragile, "best_suites": [names]}
        elif fragile == current["fragile_pairs"]:
            current["best_suites"].append(names)
    losses = {}
    for index, name in enumerate(labels):
        projected = {r[:index] + r[index+1:] for r in classes}
        losses[name] = {
            "pairs_separated_only_by_this_test": masks[1 << index],
            "classes_lost_if_omitted": len(classes)-len(projected),
        }
    return {
        "observable_classes": len(classes),
        "class_pairs": sum(masks.values()),
        "full_suite_fragile_pairs": sum(masks[1 << i] for i in range(width)),
        "tolerates_any_one_missing_test": not any(masks[1 << i] for i in range(width)),
        "full_suite_one_test_loss": losses,
        "minimum_fragile_pairs_by_separating_suite_size": dict(sorted(frontier.items())),
    }


if __name__ == "__main__":
    print(json.dumps(audit(signatures(), [name for name, _, _ in DATA["cases"]]),
                     indent=2, sort_keys=True))
