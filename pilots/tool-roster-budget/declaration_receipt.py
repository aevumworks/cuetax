"""Bind a named tool roster to independently approved full wire declarations."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

from receipt import MAX_BYTES, MAX_NAMES, plan, review as roster_review, sha, unique, valid_name, read


def number(raw):
    if len(raw)>160:
        raise ValueError("number budget")
    n=Decimal(raw)
    if not n.is_finite() or abs(n.as_tuple().exponent)>1000 or abs(n.adjusted())>1000:
        raise ValueError("number exponent budget")
    return n


def integer(raw):
    if len(raw)>160:
        raise ValueError("integer budget")
    return int(raw)


def invalid(_):
    raise ValueError("nonfinite number")


def decode(raw):
    if len(raw)>MAX_BYTES:
        raise ValueError("JSON byte budget")
    obj=json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_float=number,
                   parse_int=integer,parse_constant=invalid)
    stack=[(obj,0)];count=0
    while stack:
        x,depth=stack.pop();count+=1
        if depth>32 or count>250000:
            raise ValueError("JSON tree budget")
        if isinstance(x,dict):
            for k,v in x.items():
                k.encode("utf8")
                stack.append((v,depth+1))
        elif isinstance(x,list):
            stack.extend((v,depth+1) for v in x)
        elif isinstance(x,str):
            x.encode("utf8")
    return obj


def same(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


def declarations(items):
    if (not isinstance(items,list) or len(items)>MAX_NAMES
            or any(not isinstance(x,dict) or not valid_name(x.get("name")) for x in items)):
        raise ValueError("explicit declaration list required")
    return items


def review(roster_raw, approved_raw, observed_raw, roster_pin, declaration_pin):
    if not isinstance(declaration_pin,str) or sha(approved_raw)!=declaration_pin:
        raise ValueError("approved declaration pin mismatch")
    selected=plan(roster_raw,roster_pin)["selected"]
    expected=declarations(decode(approved_raw))
    if [item["name"] for item in expected]!=selected:
        raise ValueError("approved declarations do not describe the selected roster")
    # The name-only gate still independently verifies cap, group identity and order.
    roster=roster_review(roster_raw,observed_raw,roster_pin)
    body=decode(observed_raw)
    actual=declarations([item for wrapper in body["tools"] for item in wrapper["functionDeclarations"]])
    changed=None;field_counts=None
    if roster["matched"]:
        changed=sum(not same(x,y) for x,y in zip(expected,actual))
        field_counts={"description":0,"parameters":0,"response":0,"other":0}
        for x,y in zip(expected,actual):
            for k in x.keys()|y.keys():
                if k=="name":continue
                if k in x and k in y and same(x[k],y[k]):continue
                category=("description" if k=="description" else
                          "parameters" if k in ("parameters","parametersJsonSchema","parameters_json_schema") else
                          "response" if k in ("response","responseJsonSchema","response_json_schema") else "other")
                field_counts[category]+=1
    return {"matched":roster["matched"] and changed==0,
            "roster_matches":roster["matched"],"changed_declarations":changed,
            "changed_fields":field_counts,"declaration_contract_sha256":declaration_pin,
            "roster_contract_sha256":roster_pin,"declaration_count":len(actual),
            "dispatch_authorized":False,
            "scope":"exact selected wire declarations; not schema semantic equivalence or tool execution"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("roster",type=Path);p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-roster-sha256",required=True)
    p.add_argument("--require-declaration-sha256",required=True)
    a=p.parse_args()
    try:r=review(read(a.roster),read(a.approved),read(a.observed),
                 a.require_roster_sha256,a.require_declaration_sha256)
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError,InvalidOperation):
        p.exit(2,"tool declaration identity unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
