"""Exact bounded optional-context selection under explicit literal token budget and weights."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path

from check import read_selected
from token_budget import ENCODINGS, SEPARATOR

MAX_BYTES=64*1024


def select(files, weights, required, budget, count):
    names=list(files)
    if (not 1<=len(names)<=8 or sum(map(len,files.values()))>MAX_BYTES
            or set(weights)!=set(names) or any(type(v) is not int or not 0<=v<=1000 for v in weights.values())
            or len(required)!=len(set(required)) or not set(required)<=set(names)
            or type(budget) is not int or not 0<=budget<=100000):
        raise ValueError("invalid bounded selection plan")
    mandatory=set(required)
    texts={n:files[n].decode("utf-8",errors="strict") for n in names}
    optional=[n for n in names if n not in mandatory]

    def evaluate(chosen):
        paths=[n for n in names if n in chosen]
        assembled=SEPARATOR.join(texts[n] for n in paths)
        tokens=count(assembled)
        return {"paths":paths,"tokens":tokens,"weight":sum(weights[n] for n in paths)}
    baseline=evaluate(mandatory)
    feasible=[]
    for flags in itertools.product((False,True),repeat=len(optional)):
        row=evaluate(mandatory|{n for n,yes in zip(optional,flags) if yes})
        if row["tokens"]<=budget:feasible.append(row)
    # Maximize only declared weight. Deterministic tie-break: fewer tokens,
    # then lexicographic ordered path list. No automatic instruction deletion.
    best=min(feasible,key=lambda r:(-r["weight"],r["tokens"],r["paths"])) if feasible else None
    greedy=mandatory.copy()
    for n in optional:
        candidate=greedy|{n}
        if evaluate(candidate)["tokens"]<=budget:greedy=candidate
    greedy_row=evaluate(greedy)
    return {"budget":budget,"required_only":baseline,"candidates":2**len(optional),
            "feasible":len(feasible),"optimal":best,
            "order_greedy":greedy_row if greedy_row["tokens"]<=budget else None,
            "source_sha256":{n:hashlib.sha256(files[n]).hexdigest() for n in names}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("plan",type=Path)
    a=p.parse_args()
    try:
        import tiktoken
        if a.plan.stat().st_size>65536:raise ValueError("plan too large")
        plan=json.loads(a.plan.read_text(encoding="utf-8"))
        order=plan["order"];weights=plan["weights"];required=plan["required"];budget=plan["budget"]
        if not isinstance(order,list) or not 1<=len(order)<=8 or not isinstance(weights,dict) or not isinstance(required,list):
            raise ValueError("invalid plan shape")
        files=read_selected(a.root,order)
        result={}
        for name in ENCODINGS:
            enc=tiktoken.get_encoding(name)
            result[name]=select(files,weights,required,budget,lambda text:len(enc.encode_ordinary(text)))
    except (OSError,ValueError,TypeError,KeyError,ImportError,RecursionError):
        p.exit(2,"token selection unavailable\n")
    print(json.dumps({"tiktoken":tiktoken.__version__,"separator":"two_lf","results":result},sort_keys=True,indent=2))
    return int(any(r["optimal"] is None for r in result.values()))


if __name__=="__main__":raise SystemExit(main())
