"""Find a two-case extension for single-omission resilience in a finite rubric."""
import json
from itertools import combinations

from extend_suite import P, Q, row_catalog, semantic_key
from score import DATA, evaluate


def catalog():
    policies = list({semantic_key(p): p for p in P}.values())
    rows = list(row_catalog())
    cases = [r for _, r, _ in DATA["cases"]] + [[r] for r in rows]
    columns = list(dict.fromkeys(tuple(evaluate(p, Q, c) for p in policies) for c in cases))
    return policies, rows, columns


def analyze():
    policies, rows, columns = catalog()
    pairs = list(combinations(range(len(policies)), 2))
    distances = [sum(c[a] != c[b] for c in columns) for a, b in pairs]
    if not all(distances):
        raise ValueError("the starting catalog must separate all semantic classes")
    fragile = [pair for pair, d in zip(pairs, distances, strict=True) if d == 1]
    full = (1 << len(fragile)) - 1
    known = set(columns)
    masks = {}
    checked = 0
    # Precedence cannot affect a list containing only one fingerprint kind.
    for i, j in combinations(range(len(rows)), 2):
        if (rows[i]["fingerprint"] == Q["fingerprint"]) == (rows[j]["fingerprint"] == Q["fingerprint"]):
            continue
        checked += 1
        column = tuple(evaluate(p, Q, [rows[i], rows[j]]) for p in policies)
        if column in known:
            continue
        mask = sum(1 << k for k, (a, b) in enumerate(fragile) if column[a] != column[b])
        if mask:
            masks.setdefault(mask, (i, j, column))
    # Require new outcome columns, not repeated versions of a test with
    # an identical verdict for every policy. Distinct coverage masks
    # guarantee distinct outcome columns and do not lose two-mask solutions.
    if full in masks:
        selected = [masks[full]]
    else:
        selected = next(([masks[a], masks[b]] for a, b in combinations(masks, 2)
                         if a | b == full), None)
    if selected is None:
        raise ValueError("no extension of at most two tests")
    extended = columns + [c for _, _, c in selected]
    after = min(sum(c[a] != c[b] for c in extended) for a, b in pairs)
    assert after >= 2
    return {
        "semantic_classes": len(policies),
        "class_pairs": len(pairs),
        "original_and_single_row_cases": len(DATA["cases"]) + len(rows),
        "distinct_starting_outcome_columns": len(columns),
        "starting_pairs_at_distance_one": len(fragile),
        "one_test_pairs_differ_only_in_precedence": all(
            [k for k in policies[a] if policies[a][k] != policies[b][k]] == ["conflict_precedence"]
            for a, b in fragile),
        "two_row_candidates_checked": checked,
        "new_nonzero_fragility_masks": len(masks),
        "one_new_distinct_column_suffices": full in masks,
        "minimum_extension_size_in_catalog": len(selected),
        "selected_two_row_cases": [[rows[i], rows[j]] for i, j, _ in selected],
        "distinct_extended_outcome_columns": len(extended),
        "minimum_extended_pairwise_distance": after,
    }


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2, sort_keys=True))
