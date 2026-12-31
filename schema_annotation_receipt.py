"""Compare explicit per-property annotations in a converted schema."""
import argparse
import hashlib
import json
from pathlib import Path

FIELDS=("description","title","default")
def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))

def review(plan,converted):
    if not isinstance(plan,dict) or not 1<=len(plan)<=1024:
        raise ValueError("approved property annotations required")
    if not isinstance(converted,dict) or not isinstance(converted.get("properties"),dict):
        raise ValueError("converted property mapping required")
    rows=[]
    for name,fields in plan.items():
        if not isinstance(name,str) or not name or not isinstance(fields,dict) or not fields or set(fields)-set(FIELDS):
            raise ValueError("only explicitly selected property annotations")
        observed=converted["properties"].get(name,{})
        if not isinstance(observed,dict):raise ValueError("converted property not an object")
        for field,wanted in fields.items():
            present=field in observed
            received=observed.get(field)
            rows.append({"property":name,"field":field,"present":present,
                         "match":present and canonical(wanted)==canonical(received)})
    return {"match":all(r["match"] for r in rows),"checked":len(rows),
            "different":sum(not r["match"] for r in rows),"rows":rows}

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("converted",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        with a.plan.open("rb") as f:raw=f.read(1024*1024+1)
        if len(raw)>1024*1024 or hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("plan mismatch")
        with a.converted.open("rb") as f:out=f.read(8*1024*1024+1)
        if len(out)>8*1024*1024:raise ValueError("converted budget")
        r=review(json.loads(raw,object_pairs_hook=unique),json.loads(out,object_pairs_hook=unique))
    except (OSError,ValueError,TypeError):
        p.exit(2,"schema annotation evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["match"])
if __name__=="__main__":raise SystemExit(main())
