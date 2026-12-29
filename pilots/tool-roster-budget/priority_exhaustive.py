"""Finite subset oracle for required atomic groups and priority first-fit."""
import itertools
import json
from receipt import plan, sha


def replay():
    cases = exact = refused = underfill = 0
    example = None
    subsets = list(itertools.product((0, 1), repeat=4))
    for sizes in itertools.product(range(1, 5), repeat=4):
        groups = [{"required": False, "names": [f"g{i}_{k}" for k in range(n)]}
                  for i, n in enumerate(sizes)]
        for flags in itertools.product((False, True), repeat=4):
            for group, required in zip(groups, flags):
                group["required"] = required
            for cap in range(1, 13):
                cases += 1
                raw = json.dumps({"max_declarations": cap, "groups": groups},
                                 sort_keys=True).encode()
                # Independent full enumeration, no greedy recurrence.
                candidates = [bits for bits in subsets
                    if all(not r or b for r, b in zip(flags, bits))
                    and sum(n*b for n, b in zip(sizes, bits)) <= cap]
                if not candidates:
                    try:
                        plan(raw, sha(raw))
                    except ValueError:
                        refused += 1
                    else:
                        raise ValueError("mandatory overflow was admitted")
                    continue
                actual = plan(raw, sha(raw))
                best = max(candidates)  # caller order lexicographic priority
                expected = [i for i, b in enumerate(best) if b]
                expected_names = [name for i in expected for name in groups[i]["names"]]
                if actual["admitted_groups"] != expected or actual["selected"] != expected_names:
                    raise ValueError("priority or atomic group differs from subset oracle")
                best_fill = max(sum(n*b for n,b in zip(sizes,bits)) for bits in candidates)
                if len(expected_names) < best_fill:
                    underfill += 1
                    if example is None:
                        example = {"sizes": sizes, "mandatory": flags, "cap": cap,
                                   "chosen": expected, "chosen_count": len(expected_names),
                                   "best_utilization": best_fill}
                exact += 1
    return {"cases": cases, "lexicographic_priority_exact": exact,
            "mandatory_overflow_refused": refused,
            "underfilled_compared_to_maximum_utilization": underfill,
            "first_underfill_example": example}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
