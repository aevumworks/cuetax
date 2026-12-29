"""Compare declared emitted context and observed import reads under an explicit budget."""
import argparse
from collections import Counter
import json
from pathlib import Path
from flat_import_receipt import decode,expected,identifier,review as membership_review,sha,read,MAX_NODES


def raw(obj):return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()


def review(approved_raw, observed_raw, pin):
    if not isinstance(pin,str) or sha(approved_raw)!=pin:raise ValueError("approved read policy pin mismatch")
    p=decode(approved_raw);o=decode(observed_raw)
    if (not isinstance(p,dict) or set(p)!={"graph","max_reads","once_per_document"}
            or type(p["max_reads"]) is not int or not 0<=p["max_reads"]<=4096
            or type(p["once_per_document"]) is not bool):
        raise ValueError("bounded explicit read policy required")
    want=expected(p["graph"]);root=p["graph"]["root"];g=raw(p["graph"])
    if (not isinstance(o,dict) or set(o)!={"order","reads","trace_complete"} or o["trace_complete"] is not True
            or not isinstance(o["reads"],list) or len(o["reads"])>4096
            or any(not identifier(x) for x in o["reads"])):
        raise ValueError("complete read observation required")
    membership=membership_review(g,raw({"order":o["order"]}),sha(g))
    counts=Counter(o["reads"]);emitted=set(o["order"]);seen=set(counts)
    read_only=seen-emitted
    missing_reads=(emitted-{root})-seen
    extra_approved=seen-set(want)
    duplicate_reads=sum(v-1 for v in counts.values())
    exceeded=max(0,len(o["reads"])-p["max_reads"])
    matched=(membership["matched"] and not read_only and not missing_reads and not extra_approved
             and not exceeded and (not p["once_per_document"] or not duplicate_reads)
             and root not in seen)
    return {"matched":matched,"membership_matches":membership["matched"],"read_calls":len(o["reads"]),
            "unique_import_reads":len(seen),"read_not_emitted":len(read_only),"emitted_without_read":len(missing_reads),
            "read_outside_approved_reachability":len(extra_approved),"redundant_reads":duplicate_reads,
            "read_budget_exceeded_by":exceeded,"supplied_root_reread":root in seen,"contract_sha256":pin,
            "dispatch_authorized":False,
            "scope":"observed scoped read calls during one supplied-root import; not file freshness, all filesystem access, or authorization"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-policy-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.approved),read(a.observed),a.require_policy_sha256)
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError):p.exit(2,"flat import read observation unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
