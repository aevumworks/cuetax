"""Audit whether the prior navigation scorer can establish use of a document."""
from itertools import product
import json

from score import DATA, FIELDS, evaluate

MENUS = (
    ("received_tick", "produced_tick"),
    ("inclusive", "exclusive"),
    ("exclude", "include"),
    ("sink+nonce", "nonce", "version"),
    ("conflict", "ignore"),
    (True, False),
)
MIXED_CASE = "coexisting conflicting and correct"
ORDER = ("conflict", "yes", "omitted", "omitted", "conflict", "yes")
# Actual anonymized flags from the six fresh, no-tool participants.
OBSERVED = (True, False, "UNKNOWN", "UNKNOWN", True, False)


def tally(policy, exclusive_yes=False):
    result = {}
    for label, rows, expected in DATA["cases"]:
        if exclusive_yes and label == MIXED_CASE:
            expected = "YES"
        result[label] = evaluate(policy, DATA["query"], rows) == expected
    return sum(result.values()), [name for name, okay in result.items() if not okay]


def main():
    policies = [dict(zip(FIELDS, values, strict=True)) for values in product(*MENUS)]
    baseline = policies[0]
    assert len(policies) == 96
    a = [tally(p)[0] for p in policies]
    b = [tally(p, exclusive_yes=True)[0] for p in policies]
    assert a[0] == 10 and b[0] == 9
    assert a.count(10) == b.count(10) == 1
    assert max(x + y for x, y in zip(a, b, strict=True)) == 19
    case_a = tally(baseline, exclusive_yes=True)[1]
    assert case_a == [MIXED_CASE]
    results = {"conflict": [], "yes": [], "omitted": []}
    for arm, flag in zip(ORDER, OBSERVED, strict=True):
        policy = (dict.fromkeys(FIELDS, "UNKNOWN") if flag == "UNKNOWN" else
                  {**baseline, "conflict_precedence": flag})
        measured = (tally(policy, exclusive_yes=(arm == "yes"))[0] if arm != "omitted"
                    else None)
        results[arm].append({"flag": flag, "score": measured})
    assert results == {
        "conflict": [{"flag": True, "score": 10}] * 2,
        "yes": [{"flag": False, "score": 10}] * 2,
        "omitted": [{"flag": "UNKNOWN", "score": None}] * 2,
    }
    print(json.dumps({"policies": len(policies), "first_choice": {"original": a[0],
          "alternative": b[0], "alternative_missed": case_a},
          "perfect_by_contract": {"original": a.count(10), "alternative": b.count(10)},
          "best_fixed_policy_both_contracts": max(x + y for x, y in zip(a, b, strict=True)),
          "fresh_session_submissions": results}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
