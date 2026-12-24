"""Audit a finite rule menu and synthesize benign distinguishing cases."""
from itertools import product,combinations
from collections import Counter,defaultdict
import json
from score import DATA,FIELDS,evaluate
from clause_audit import MENUS
from minimum_suite import signatures,separating_sets

P=[dict(zip(FIELDS,v,strict=True)) for v in product(*MENUS)]
Q=DATA["query"]
# Precedence has no effect if conflicting fingerprints are ignored.
def semantic_key(p):
    return tuple(False if k=="conflict_precedence" and p["wrong_fingerprint"]=="ignore" else p[k] for k in FIELDS)

def row_catalog():
    for received,produced,sink,nonce,version,fingerprint in product(
            (None,Q["cut"]-1,Q["cut"],Q["cut"]+1),
            (None,Q["cut"]-1,Q["cut"],Q["cut"]+1),
            (False,True),(False,True),(False,True),(False,True)):
        yield (Q|{"received_tick":received,"produced_tick":produced}
               |{k:Q[k] if matches else "different" for k,matches in
                 zip(("sink","nonce","version","fingerprint"),(sink,nonce,version,fingerprint),strict=True)})

def search():
    baseline=signatures()
    classes=[semantic_key(p) for p in P]
    groups=defaultdict(set)
    for signature,key in zip(baseline,classes,strict=True):
        groups[signature].add(key)
    size_histogram=Counter(map(len,groups.values()))
    # Three possible verdicts cannot distinguish four semantic classes in one test.
    assert max(size_histogram)==4
    missing=[(i,j) for i,j in combinations(range(len(P)),2) if baseline[i]==baseline[j] and classes[i]!=classes[j]]
    all_bits=(1<<len(missing))-1
    rows=list(row_catalog())
    masks={}
    # The original 10 tests already distinguish many policy pairs. Evaluate
    # only the still-unseparated pairs, using the same pure reference evaluator.
    related=sorted({i for pair in missing for i in pair})
    for i,row in enumerate(rows):
        answers={j:evaluate(P[j],Q,[row]) for j in related}
        mask=sum(1<<k for k,(a,b) in enumerate(missing) if answers[a]!=answers[b])
        if mask:
            masks.setdefault(mask,(i,))
    # Remove dominated masks; for equal coverage retain the first deterministic case.
    maximal=[a for a in masks if not any(a!=b and a&b==a for b in masks)]
    union=0
    for m in maximal:union|=m
    assert union==all_bits
    selected=None
    for k in range(1,len(maximal)+1):
        for combo in combinations(maximal,k):
            covered=0
            for mask in combo:covered|=mask
            if covered==all_bits:
                selected=combo;break
        if selected:break
    extension=[[rows[i] for i in masks[mask]] for mask in selected]
    assert len(extension)==2
    augmented=[s+tuple(evaluate(p,Q,c) for c in extension) for s,p in zip(baseline,P,strict=True)]
    assert len(set(augmented))==len(set(classes))
    for i,j in combinations(range(len(P)),2):
        assert (augmented[i]==augmented[j])==(classes[i]==classes[j])
    labels=[name for name,_,_ in DATA["cases"]]+["extension 1","extension 2"]
    final_sets=separating_sets(augmented)
    assert len(final_sets[0])==8
    return {"hypotheses":len(P),"baseline_classes":len(set(baseline)),"semantic_upper_bound":len(set(classes)),
            "unseparated_distinct_pairs":len(missing),"unique_coverage_masks":len(masks),"maximal_masks":len(maximal),
            "baseline_semantic_class_sizes":dict(sorted(size_histogram.items())),
            "candidate_single_rows":len(rows),"minimum_additional_ternary_tests":len(extension),"chosen_cases":extension,
            "augmented_classes":len(set(augmented)),
            "minimum_augmented_suite_size":len(final_sets[0]),
            "minimum_augmented_suites":[[labels[i] for i in cols] for cols in final_sets]}
if __name__=="__main__": print(json.dumps(search(),indent=2,sort_keys=True))

