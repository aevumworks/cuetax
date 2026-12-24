"""Verify a compact one-omission-resilient suite and an exact lower bound."""
from itertools import combinations
import json
from pathlib import Path

from mixed_resilience import catalog
from extend_suite import Q
from score import DATA, evaluate

# Found by binary set multicover and its LP relaxation (SciPy 1.17.0).
# Zero-based indices refer to the deterministic catalog below. Integer
# dual weights are scaled by 2; verification needs no numerical solver.
SELECTED = (1, 3, 6, 7, 29, 39, 62, 65, 84, 94, 152, 153, 154)
PAIR_WEIGHTS = {0: 2, 158: 1, 761: 1, 1178: 2, 1382: 1, 1655: 1,
                1925: 1, 2012: 1, 2490: 2, 2501: 2, 2540: 1}
UPPER_WEIGHTS = {6: 2, 7: 2}


def full_catalog():
    policies, rows, starting = catalog()
    extension = json.loads(Path(__file__).with_name("mixed-resilience-observed.json").read_text())
    named = [(name, case) for name, case, _ in DATA["cases"]]
    named += [(f"single row {i}", [row]) for i, row in enumerate(rows)]
    named += [(f"mixed extension {i+1}", case)
              for i, case in enumerate(extension["selected_two_row_cases"])]
    unique = {}
    for name, case in named:
        col = tuple(evaluate(p, Q, case) for p in policies)
        unique.setdefault(col, (name, case))
    columns = list(unique)
    assert columns[:len(starting)] == starting
    return policies, columns, list(unique.values())


def prove_lower_bound(columns, pairs, pair_weights, upper_weights, *, scale=2, distance=2):
    if scale <= 0:
        raise ValueError("positive scale required")
    if any(i not in range(len(pairs)) or type(w) is not int or w < 0
           for i, w in pair_weights.items()):
        raise ValueError("invalid pair weight")
    if any(i not in range(len(columns)) or type(w) is not int or w < 0
           for i, w in upper_weights.items()):
        raise ValueError("invalid upper weight")
    loads = [
        sum(w for i, w in pair_weights.items() if col[pairs[i][0]] != col[pairs[i][1]])
        for col in columns
    ]
    if any(load > scale + upper_weights.get(j, 0) for j, load in enumerate(loads)):
        raise ValueError("dual certificate violates a column constraint")
    # Each pair must be seen at least distance times. Every selected
    # column costs scale; its extra allowance can be counted at most once.
    numerator = distance*sum(pair_weights.values()) - sum(upper_weights.values())
    return (numerator + scale - 1) // scale


def verify_suite(columns, pairs, selected):
    if len(set(selected)) != len(selected) or any(i not in range(len(columns)) for i in selected):
        raise ValueError("selected columns must be distinct catalog indices")
    return min(sum(columns[k][a] != columns[k][b] for k in selected) for a, b in pairs)


def report():
    policies, columns, named = full_catalog()
    pairs = list(combinations(range(len(policies)), 2))
    minimum = prove_lower_bound(columns, pairs, PAIR_WEIGHTS, UPPER_WEIGHTS)
    distance = verify_suite(columns, pairs, SELECTED)
    assert distance >= 2 and len(SELECTED) == minimum
    return {
        "classes": len(policies), "pairs": len(pairs), "candidate_columns": len(columns),
        "minimum_robust_suite_size": minimum, "minimum_selected_distance": distance,
        "selected_cases": [{"column": i, "name": named[i][0], "rows": named[i][1]} for i in SELECTED],
        "certificate": {"scale": 2, "pair_weights": PAIR_WEIGHTS, "upper_weights": UPPER_WEIGHTS},
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
