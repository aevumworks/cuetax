"""Review flat context membership under an independently approved import graph."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import re

MAX_BYTES=1024*1024
MAX_NODES=256


def sha(raw):return hashlib.sha256(raw).hexdigest()


def identifier(x):return isinstance(x,str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",x) is not None


def decode(raw):
    if len(raw)>MAX_BYTES:raise ValueError("JSON budget")
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError("duplicate JSON member")
            result[key]=value
        return result
    def invalid(_):raise ValueError("unsupported number")
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_constant=invalid,parse_float=invalid)


def expected(contract):
    if (not isinstance(contract,dict) or set(contract)!={"root","max_depth","edges","approved_order"}
            or not identifier(contract["root"]) or type(contract["max_depth"]) is not int
            or not 0<=contract["max_depth"]<=MAX_NODES or not isinstance(contract["edges"],dict)
            or not 1<=len(contract["edges"])<=MAX_NODES or contract["root"] not in contract["edges"]):
        raise ValueError("bounded import graph required")
    edges=contract["edges"]
    for name,children in edges.items():
        if (not identifier(name) or not isinstance(children,list) or len(children)>MAX_NODES
                or any(not identifier(v) or v not in edges for v in children)):
            raise ValueError("undeclared child or invalid graph")
    # Independent shortest-distance oracle; not a recursive first-encounter replay.
    depth={contract["root"]:0};todo=deque(depth)
    while todo:
        name=todo.popleft();d=depth[name]
        if d==contract["max_depth"]:continue
        for child in edges[name]:
            if child not in depth:depth[child]=d+1;todo.append(child)
    order=contract["approved_order"]
    if order is not None and (not isinstance(order,list) or any(not identifier(x) for x in order)
                              or len(order)!=len(depth) or set(order)!=set(depth)):
        raise ValueError("explicit order must cover exactly the reachable set")
    return depth


def review(approved_raw,observed_raw,pin):
    if not isinstance(pin,str) or sha(approved_raw)!=pin:raise ValueError("approved graph pin mismatch")
    p=decode(approved_raw);o=decode(observed_raw);want=expected(p)
    if (not isinstance(o,dict) or set(o)!={"order"} or not isinstance(o["order"],list)
            or len(o["order"])>MAX_NODES*2 or any(not identifier(x) for x in o["order"])):
        raise ValueError("bounded structured observation required")
    order=o["order"];seen=set(order)
    missing=set(want)-seen;extra=seen-set(want)
    duplicate=len(order)-len(seen)
    ordered=None if p["approved_order"] is None else order==p["approved_order"]
    return {"matched":not missing and not extra and not duplicate and ordered is not False,
            "expected_documents":len(want),"observed_documents":len(order),"missing_documents":len(missing),
            "unexpected_documents":len(extra),"duplicate_documents":duplicate,"approved_order_matches":ordered,
            "contract_sha256":pin,"scope":"declared bounded graph and optional approved order; not file bytes, permissions, or model semantics",
            "dispatch_authorized":False}


def read(path):
    with path.open("rb") as stream:return stream.read(MAX_BYTES+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-graph-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.approved),read(a.observed),a.require_graph_sha256)
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError):p.exit(2,"flat import evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
