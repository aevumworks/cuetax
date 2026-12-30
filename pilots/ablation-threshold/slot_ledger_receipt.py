"""Bind a declared A/B/C panel to an exact attempt roster before score bounds."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from missing_panel_bounds import bounds

LIMIT=512*1024


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate member")
        result[k]=v
    return result


def parse(raw):
    if not isinstance(raw,bytes) or not 1<=len(raw)<=LIMIT:raise ValueError("bounded JSON")
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique)


def ident(v):
    if not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",v):
        raise ValueError("literal opaque identifier required")
    return v


def review(plan_raw,ledger_raw,pin):
    if hashlib.sha256(plan_raw).hexdigest()!=pin:raise ValueError("approved plan digest")
    p=parse(plan_raw);o=parse(ledger_raw)
    if not isinstance(p,dict) or set(p)!={"blocks","score_max","threshold","replacement_policy"}:
        raise ValueError("plan fields")
    if p["replacement_policy"] not in ("none","one_technical_retry"):raise ValueError("replacement policy")
    blocks=p["blocks"]
    if not isinstance(blocks,list) or not 1<=len(blocks)<=6:raise ValueError("bounded blocks")
    roster=[];block_ids=set()
    for b in blocks:
        if not isinstance(b,dict) or set(b)!={"id","A","B","C"}:raise ValueError("block shape")
        bid=ident(b["id"])
        if bid in block_ids:raise ValueError("duplicate block")
        block_ids.add(bid)
        roster.extend(ident(b[a]) for a in "ABC")
    if len(roster)!=len(set(roster)):raise ValueError("duplicate slot")
    # Validate rubric separately even when ledger is incomplete.
    bounds([[None,None,None]],p["threshold"],p["score_max"])
    if not isinstance(o,list) or len(o)>18:raise ValueError("ledger roster")
    entries={};seen=set()
    for row in o:
        if not isinstance(row,dict) or set(row)!={"slot","attempts"}:raise ValueError("ledger fields")
        slot=ident(row["slot"])
        if slot in entries:raise ValueError("duplicate slot ledger")
        attempts=row["attempts"]
        if not isinstance(attempts,list) or len(attempts)>2:raise ValueError("bounded attempt history")
        if len(attempts)==2 and p["replacement_policy"]!="one_technical_retry":raise ValueError("unapproved replacement")
        score=None
        for i,attempt in enumerate(attempts):
            if not isinstance(attempt,dict) or set(attempt)!={"id","state","score","reason","evidence_sha256"}:raise ValueError("attempt fields")
            aid=ident(attempt["id"])
            if aid in seen:raise ValueError("duplicate attempt")
            seen.add(aid)
            reason=attempt["reason"];evidence=attempt["evidence_sha256"]
            if not isinstance(reason,str) or not 1<=len(reason)<=512 or not isinstance(evidence,str) or not re.fullmatch(r"[0-9a-f]{64}",evidence):
                raise ValueError("attempt reason and retained evidence digest required")
            state=attempt["state"];v=attempt["score"]
            if state=="scored":
                if type(v) is not int or not 0<=v<=p["score_max"]:raise ValueError("invalid score")
                if i+1<len(attempts):raise ValueError("scored attempt cannot be replaced")
                score=v
            elif state=="technical_unscored":
                if v is not None:raise ValueError("unscored attempt must have null")
            else:raise ValueError("unsupported attempt state")
        entries[slot]=score
    missing=sorted(set(roster)-entries.keys());extra=sorted(entries.keys()-set(roster))
    if missing or extra:
        return {"complete_roster":False,"missing_slots":missing,"extra_slots":extra,"panel":None,"bounds":None}
    panel=[[entries[b[a]] for a in "ABC"] for b in blocks]
    return {"complete_roster":True,"approved_plan_sha256":pin,"attempt_count":len(seen),
            "panel":panel,"bounds":bounds(panel,p["threshold"],p["score_max"]),
            "randomization_or_blinding_proven":False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("ledger",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:return f.read(LIMIT+1)
    try:r=review(read(a.plan),read(a.ledger),a.require_plan_sha256)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"slot ledger evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["complete_roster"])


if __name__=="__main__":raise SystemExit(main())
