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
def required_spans(prior,rows):
    if not isinstance(rows,list) or len(rows)>32:raise ValueError("required range budget")
    ranges=[];digests=set();spans=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"offset","size","sha256"} or not uint(row["offset"],len(prior)) or not uint(row["size"],65536) or not row["size"] or not digest(row["sha256"]):raise ValueError("required range shape")
        start,end=row["offset"],row["offset"]+row["size"]
        if end>len(prior) or (start and prior[start-1:start]!=b"\n") or (end<len(prior) and prior[end-1:end]!=b"\n"):raise ValueError("required range must be complete UTF-8 lines")
        raw=prior[start:end];raw.decode("utf8")
        if sha(raw)!=row["sha256"] or row["sha256"] in digests:raise ValueError("required range identity")
        digests.add(row["sha256"]);ranges.append((start,end));spans.append(raw)
    ordered=sorted(ranges)
    if any(a[1]>b[0] for a,b in zip(ordered,ordered[1:])):raise ValueError("overlapping approved ranges")
    return spans

def retention(raw,spans):
    framed=b"\n"+raw;missing=[];duplicate=[]
    for i,span in enumerate(spans):
        pattern=b"\n"+span+(b"" if span.endswith(b"\n") else b"\n")
        search=framed if span.endswith(b"\n") else framed+b"\n"
        at=search.find(pattern)
        if at<0:missing.append(i)
        elif search.find(pattern,at+1)>=0:duplicate.append(i)
    return missing,duplicate

def review(plan_raw,prior,candidates,pin):
    if not digest(pin) or sha(plan_raw)!=pin:raise ValueError("approved plan pin")
    p=load(plan_raw)
    if not isinstance(p,dict) or set(p) not in ({"prior_sha256","max_memory_bytes","candidates"},{"prior_sha256","max_memory_bytes","candidates","required_ranges"}) or not digest(p["prior_sha256"]) or sha(prior)!=p["prior_sha256"] or not uint(p["max_memory_bytes"],MAX_BYTES):raise ValueError("prior or budget")
    prior.decode("utf8")
    spans=required_spans(prior,p.get("required_ranges",[]))
    entries=p["candidates"]
    if not isinstance(entries,list) or not 1<=len(entries)<=32 or not candidates.is_dir() or candidates.is_symlink():raise ValueError("candidate budget")
    rows=[];seen=set();total=0
    for row in entries:
        if not isinstance(row,dict) or set(row)!={"id","priority","sha256"} or not isinstance(row["id"],str) or not re.fullmatch("[A-Za-z0-9_-]{1,64}",row["id"]) or row["id"].casefold() in seen or not uint(row["priority"],1000000) or not digest(row["sha256"]):raise ValueError("candidate shape")
        ident=row["id"];seen.add(ident.casefold())
        raw=read(candidates/(ident+".txt"));total+=len(raw)
        if total>16*MAX_BYTES or sha(raw)!=row["sha256"]:raise ValueError("candidate pin/aggregate budget")
        raw.decode("utf8")
        n=len(raw);missing,duplicate=retention(raw,spans)
        rows.append({"id":ident,"priority":row["priority"],"bytes":n,"fits":n<=p["max_memory_bytes"],
                     "missing_required_ordinals":missing,"duplicate_required_ordinals":duplicate,
                     "qualified":n<=p["max_memory_bytes"] and not(missing or duplicate)})
    feasible=[row for row in rows if row["qualified"]]
    selected=min(feasible,key=lambda row:(-row["priority"],row["bytes"],row["id"]))["id"] if feasible else None
    return {"matched":selected is not None,"selected":selected,"approved_plan_sha256":sha(plan_raw),
            "prior_bytes":len(prior),"limit_bytes":p["max_memory_bytes"],"remaining_prior_headroom":p["max_memory_bytes"]-len(prior),
            "required_range_count":len(spans),"candidates":rows,"scope":"byte feasibility and explicit line-aligned byte preservation; no semantic memory coverage, token estimate, automatic deletion or write"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("prior",type=Path);p.add_argument("candidates",type=Path);p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),read(a.prior),a.candidates,a.require_plan_sha256)
    except (ValueError,OSError,TypeError,RecursionError):p.exit(2,"memory candidate evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
