"""Select one explicitly approved complete memory candidate by exact UTF-8 bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat

MAX_BYTES=2*1024*1024
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(v):return isinstance(v,str) and re.fullmatch("[0-9a-f]{64}",v) is not None
def uint(v,maxv):return type(v)==int and 0<=v<=maxv
def read(p):
    if not stat.S_ISREG(p.lstat().st_mode):raise ValueError("ordinary input required")
    with p.open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("byte budget")
    return raw
def load(raw):
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate JSON member")
            out[k]=v
        return out
    def reject(_):raise ValueError("nonfinite value")
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_constant=reject)
def review(plan_raw,prior,candidates,pin):
    if not digest(pin) or sha(plan_raw)!=pin:raise ValueError("approved plan pin")
    p=load(plan_raw)
    if not isinstance(p,dict) or set(p)!={"prior_sha256","max_memory_bytes","candidates"} or not digest(p["prior_sha256"]) or sha(prior)!=p["prior_sha256"] or not uint(p["max_memory_bytes"],MAX_BYTES):raise ValueError("prior or budget")
    prior.decode("utf8")
    entries=p["candidates"]
    if not isinstance(entries,list) or not 1<=len(entries)<=32 or not candidates.is_dir() or candidates.is_symlink():raise ValueError("candidate budget")
    rows=[];seen=set();total=0
    for row in entries:
        if not isinstance(row,dict) or set(row)!={"id","priority","sha256"} or not isinstance(row["id"],str) or not re.fullmatch("[A-Za-z0-9_-]{1,64}",row["id"]) or row["id"].casefold() in seen or not uint(row["priority"],1000000) or not digest(row["sha256"]):raise ValueError("candidate shape")
        ident=row["id"];seen.add(ident.casefold())
        raw=read(candidates/(ident+".txt"));total+=len(raw)
        if total>16*MAX_BYTES or sha(raw)!=row["sha256"]:raise ValueError("candidate pin/aggregate budget")
        raw.decode("utf8")
        n=len(raw);rows.append({"id":ident,"priority":row["priority"],"bytes":n,"fits":n<=p["max_memory_bytes"]})
    feasible=[row for row in rows if row["fits"]]
    selected=min(feasible,key=lambda row:(-row["priority"],row["bytes"],row["id"]))["id"] if feasible else None
    return {"matched":selected is not None,"selected":selected,"approved_plan_sha256":sha(plan_raw),
            "prior_bytes":len(prior),"limit_bytes":p["max_memory_bytes"],"remaining_prior_headroom":p["max_memory_bytes"]-len(prior),
            "candidates":rows,"scope":"byte feasibility of explicitly approved complete candidates; no semantic memory coverage, token estimate, automatic deletion or write"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("prior",type=Path);p.add_argument("candidates",type=Path);p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),read(a.prior),a.candidates,a.require_plan_sha256)
    except (ValueError,OSError,TypeError,RecursionError):p.exit(2,"memory candidate evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
