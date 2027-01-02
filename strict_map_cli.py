"""Inspect an explicit closed schema and verify exact integer-map handoff."""
import argparse,hashlib,json,sys
from pathlib import Path
from closed_integer_map import encode,decode_json
from closed_object_receipt import inspect_schema

def read(path,pin=None):
    with Path(path).open("rb") as f: raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024 or (pin is not None and hashlib.sha256(raw).hexdigest()!=pin):raise ValueError("input budget or approved digest")
    return raw

def load(raw):
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate JSON member")
            out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=unique)

def main():
    if hasattr(sys.stdout,"reconfigure"):sys.stdout.reconfigure(encoding="utf-8")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=["inspect","encode","decode","check"])
    p.add_argument("approved")
    p.add_argument("candidate",nargs="?")
    p.add_argument("--sha256",required=True)
    a=p.parse_args()
    try:
        raw=read(a.approved,a.sha256)
        if (a.operation=="check")!=(a.candidate is not None):raise ValueError("candidate required only for check")
        if a.operation=="inspect":
            result=inspect_schema(load(raw));code=int(not result["accepted"])
        elif a.operation=="encode":
            result=encode(load(raw));code=0
        elif a.operation=="decode":
            result=decode_json(raw);code=0
        else:
            wanted=load(raw);encode(wanted)  # validate explicitly approved source
            actual=decode_json(read(a.candidate))
            missing=set(wanted)-set(actual);extra=set(actual)-set(wanted)
            changed={k for k in set(wanted)&set(actual) if wanted[k]!=actual[k]}
            result=dict(accepted=not (missing or extra or changed),missing=len(missing),extra=len(extra),changed=len(changed))
            code=int(not result["accepted"])
    except (ValueError,TypeError,KeyError,OSError,RecursionError) as exc:
        print(json.dumps({"accepted":False,"error":"invalid or unavailable evidence"}));return 2
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2));return code

if __name__=="__main__":raise SystemExit(main())
