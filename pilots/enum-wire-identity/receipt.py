"""Check a closed, typed enum schema and actual parser projection against approved wire tokens."""
import argparse
import hashlib
import json
from pathlib import Path

def key(v):
    if type(v) is str and len(v)<=4096:return ("string",v)
    if type(v) is bool:return ("boolean",v)
    if type(v) is int and abs(v)<=9007199254740991:return ("integer",v)
    raise ValueError("unsupported token")
def symbol(v):return type(v) is str and 0<len(v)<=256
def review(contract,observed):
    if type(contract) is not dict or set(contract)!={"schema","mapping"} or contract["schema"]!="cuetax.enum-wire-identity.v1" or type(contract["mapping"]) is not list or not 1<=len(contract["mapping"])<=4096:
        raise ValueError("contract")
    if type(observed) is not dict or set(observed)!={"schema","parsed"} or type(observed["schema"]) is not dict or type(observed["parsed"]) is not list or len(observed["parsed"])>8192:
        raise ValueError("observation")
    m={};names=set()
    for row in contract["mapping"]:
        if type(row) is not dict or set(row)!={"symbol","wire"} or not symbol(row["symbol"]) or row["symbol"] in names:raise ValueError("approved identity")
        names.add(row["symbol"]);m.setdefault(key(row["wire"]),[]).append(row["symbol"])
    s=observed["schema"]
    if set(s)!={"type","enum"} or s["type"] not in ("string","boolean","integer") or type(s["enum"]) is not list or not 1<=len(s["enum"])<=4096:
        raise ValueError("unsupported schema")
    offered=[key(v) for v in s["enum"]]
    if any(k[0]!=s["type"] for k in offered):raise ValueError("schema type conflict")
    actual={}
    for p in observed["parsed"]:
        if type(p) is not dict or set(p)!={"wire","symbol"} or not (p["symbol"] is None or symbol(p["symbol"])):raise ValueError("parser evidence")
        k=key(p["wire"])
        if k in actual:raise ValueError("duplicate parser result")
        actual[k]=p["symbol"]
    schema_set=set(offered)
    need=set(m)|schema_set
    report={
      "ambiguous_tokens":sum(len(v)>1 for v in m.values()),
      "duplicate_schema_tokens":len(offered)-len(schema_set),
      "missing_schema_tokens":len(set(m)-schema_set),
      "extra_schema_tokens":len(schema_set-set(m)),
      "missing_parser_observations":len(need-set(actual)),
      "wrong_canonical_projections":sum(k in actual and actual[k]!=v for k,vs in m.items() for v in vs),
      "unparseable_schema_tokens":sum(k in actual and actual[k] is None for k in schema_set),
    }
    return {"matched":not any(report.values()),**report}
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate key")
        out[k]=v
    return out
def load(path):
    with Path(path).open("rb") as f:b=f.read(1024*1024+1)
    if len(b)>1024*1024:raise ValueError("input budget")
    return b,json.loads(b,object_pairs_hook=unique)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("contract");p.add_argument("observation");p.add_argument("--require-contract-sha256",required=True);a=p.parse_args()
    try:
        b,c=load(a.contract)
        if hashlib.sha256(b).hexdigest()!=a.require_contract_sha256:raise ValueError("pin")
        _,o=load(a.observation);r=review(c,o)
    except (ValueError,OSError,UnicodeError,RecursionError):p.exit(2,"enum wire evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
