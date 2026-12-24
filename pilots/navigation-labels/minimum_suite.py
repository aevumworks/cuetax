"""Enumerate minimal separating suites for this finite policy menu.

This is a property of the existing synthetic rubric, not an agent trial.
"""
from collections import Counter
from itertools import combinations, product
import json
from score import DATA, FIELDS, evaluate
from clause_audit import MENUS, MIXED_CASE


def signatures():
    return [tuple(evaluate(dict(zip(FIELDS, values, strict=True)), DATA["query"], rows)
                  for _,rows,_ in DATA["cases"])
            for values in product(*MENUS)]


def separating_sets(rows, target=None):
    """Find minimum test-column sets separating target or all full signatures."""
    if not rows or not rows[0] or any(len(r)!=len(rows[0]) for r in rows):
        raise ValueError("expected a nonempty rectangular signature table")
    width=len(rows[0])
    if width>16:
        raise ValueError("exhaustive search limited to at most 16 columns")
    if target is not None and rows.count(tuple(target))!=1:
        return None
    universe=set(rows)
    for k in range(width+1):
        result=[]
        for cols in combinations(range(width),k):
            if target is None:
                good=len({tuple(r[i] for i in cols) for r in universe})==len(universe)
            else:
                good=sum(all(r[i]==target[i] for i in cols) for r in rows)==1
            if good:
                result.append(cols)
        if result:
            return result
    return None


def report():
    labels=[name for name,_,_ in DATA["cases"]]
    rows=signatures()
    original=tuple(status for _,_,status in DATA["cases"])
    alternate=tuple("YES" if name==MIXED_CASE else status for name,_,status in DATA["cases"])
    def named(target):
        sets=separating_sets(rows,target)
        return {"minimum_tests":len(sets[0]),"minimal_suites":[[labels[i] for i in s] for s in sets]}
    histogram=Counter(Counter(rows).values())
    return {"hypotheses":len(rows),"full_test_count":len(labels),
            "observable_signature_classes":len(set(rows)),
            "class_size_histogram":dict(sorted(histogram.items())),
            "original":named(original),"alternative":named(alternate),
            "all_observable_classes":named(None)}


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))
