"""Verify an explicit byte-read plan's coverage and call budget without executing commands."""
import argparse
import hashlib
import json
from pathlib import Path

MAX=16*1024*1024
def sha(x):return hashlib.sha256(x).hexdigest()
def load(path,limit):
    with path.open("rb") as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError("input budget")
    return b
def decode(b):
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate member")
            out[k]=v
        return out
    return json.loads(b.decode("utf8"),object_pairs_hook=unique)
def uint(v,limit):return type(v) is int and 0<=v<=limit
def receipt(contract_raw,source,observed_raw,pin):
    if sha(contract_raw)!=pin:raise ValueError("plan hash")
    c=decode(contract_raw);o=decode(observed_raw)
    if not isinstance(c,dict) or set(c)!={"source_sha256","start","end","max_calls","max_zero_gain_streak"} or sha(source)!=c["source_sha256"]:
        raise ValueError("source contract")
    start,end=c["start"],c["end"]
    if not uint(start,len(source)) or not uint(end,len(source)) or start>=end or not uint(c["max_calls"],100000) or not c["max_calls"] or not uint(c["max_zero_gain_streak"],100000):
        raise ValueError("plan bounds")
    if not isinstance(o,dict) or set(o)!={"trace_complete","reads"} or type(o["trace_complete"]) is not bool or type(o["reads"]) is not list or len(o["reads"])>100000:
        raise ValueError("observation shape")
    covered=bytearray(end-start)
    total=0;zero=0;maxzero=0;first_violation=None;invalid=0;work=0
    for i,row in enumerate(o["reads"],1):
        if not isinstance(row,dict) or set(row)!={"offset","length","sha256"} or not uint(row["offset"],len(source)) or not uint(row["length"],len(source)) or row["offset"]+row["length"]>len(source):
            raise ValueError("read shape")
        off,n=row["offset"],row["length"]
        work+=n
        if work>64*1024*1024:raise ValueError("range byte-work budget")
        if sha(source[off:off+n])!=row["sha256"]:
            invalid+=1;gain=0
        else:
            a=max(start,off)-start;b=min(end,off+n)-start
            if a>=b:gain=0
            else:
                gain=b-a-sum(covered[a:b])
                covered[a:b]=b"\x01"*(b-a)
        total+=gain
        zero=0 if gain else zero+1;maxzero=max(maxzero,zero)
        if first_violation is None and (i>c["max_calls"] or zero>c["max_zero_gain_streak"]):
            first_violation=i
    status="unverified" if not o["trace_complete"] or invalid else "matched" if total==end-start and first_violation is None else "differs"
    return {"status":status,"calls":len(o["reads"]),"required_bytes":end-start,"covered_bytes":total,
            "maximum_zero_gain_streak":maxzero,"first_budget_violation_call":first_violation,"invalid_range_digest_count":invalid}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("contract",type=Path);p.add_argument("source",type=Path);p.add_argument("observed",type=Path);p.add_argument("--require-contract-sha256",required=True);a=p.parse_args()
    try:r=receipt(load(a.contract,65536),load(a.source,MAX),load(a.observed,MAX),a.require_contract_sha256)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"Read evidence unavailable.\n")
    print(json.dumps(r,sort_keys=True));return {"matched":0,"differs":1,"unverified":2}[r["status"]]
if __name__=="__main__":raise SystemExit(main())
