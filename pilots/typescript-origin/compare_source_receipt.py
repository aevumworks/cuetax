"""Compare two selected TypeScript program source receipts, no compiler execution."""
import argparse
import hashlib
import json
from pathlib import Path
import re

MAX_BYTES=8*1024*1024
MAX_FILES=10000
SCOPE="selected program source text and physical file origin; not complete compiler input, sandbox or build"
COUNT_FIELDS=("source_count","admitted_count","external_count","external_declaration_count","external_default_library_count","external_within_compiler_lib_count")

def load(raw):
    if len(raw)>MAX_BYTES:raise ValueError("receipt byte budget")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON member")
            d[k]=v
        return d
    def reject(_):raise ValueError("nonfinite value")
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_constant=reject)

def number(x,limit=MAX_FILES):return type(x)==int and 0<=x<=limit
def digest(x):return isinstance(x,str) and re.fullmatch("[0-9a-f]{64}",x) is not None
def validate(x):
    if not isinstance(x,dict) or set(x)!={"typescript",*COUNT_FIELDS,"diagnostics","accepted","sources","scope"}:
        raise ValueError("exact source receipt shape")
    if not isinstance(x["typescript"],str) or not re.fullmatch(r"[0-9A-Za-z.+-]{1,64}",x["typescript"]) or x["scope"]!=SCOPE:
        raise ValueError("version/scope")
    if not all(number(x[k]) for k in COUNT_FIELDS) or x["source_count"]!=x["admitted_count"]+x["external_count"] or any(x[k]>x["external_count"] for k in COUNT_FIELDS[3:]):
        raise ValueError("inconsistent counts")
    diag=x["diagnostics"]
    if not isinstance(diag,list) or len(diag)>MAX_FILES:raise ValueError("diagnostic budget")
    codes=set()
    for row in diag:
        if not isinstance(row,dict) or set(row)!={"code","count"} or not number(row["code"],2**31-1) or not number(row["count"],2**31-1) or not row["count"] or row["code"] in codes:
            raise ValueError("diagnostic shape")
        codes.add(row["code"])
    if type(x["accepted"])!=bool or x["accepted"]!=(x["external_count"]==0 and not diag):
        raise ValueError("acceptance flag contradiction")
    src=x["sources"]
    if not isinstance(src,list) or len(src)!=x["admitted_count"]:raise ValueError("source count")
    result={}
    for row in src:
        if not isinstance(row,dict) or set(row)!={"origin","path","source_text_sha256","declaration"} or row["origin"] not in ("project","compiler_lib") or not digest(row["source_text_sha256"]) or type(row["declaration"])!=bool:
            raise ValueError("source shape")
        p=row["path"]
        if not isinstance(p,str) or not 1<=len(p)<=2048 or "\\" in p or ":" in p or "\x00" in p or any(part in ("",".","..") for part in p.split("/")):
            raise ValueError("unsafe logical path")
        key=(row["origin"],p)
        if key in result:raise ValueError("duplicate source identity")
        result[key]=(row["source_text_sha256"],row["declaration"])
    return result

def compare(approved,observed,pin):
    actual=hashlib.sha256(approved).hexdigest()
    if not digest(pin) or pin!=actual:raise ValueError("approval pin mismatch")
    a,b=load(approved),load(observed);want,got=validate(a),validate(b)
    if not a["accepted"] or not want:raise ValueError("approved receipt not qualified")
    missing=[];changed=[]
    for i,(key,expected) in enumerate(sorted(want.items())):
        if key not in got:missing.append(i)
        elif expected!=got[key]:
            changed.append({"approved_source_ordinal":i,"fields":[f for f,x,y in zip(("source_text_sha256","declaration"),expected,got[key]) if x!=y]})
    extra=len(got.keys()-want.keys());version=a["typescript"]==b["typescript"]
    matched=b["accepted"] and version and not(missing or changed or extra)
    return {"matched":matched,"approved_sha256":actual,"observed_sha256":hashlib.sha256(observed).hexdigest(),
            "compiler_version_matches":version,"observed_accepted":b["accepted"],"source_count":len(want),"observed_source_count":len(got),
            "observed_external_count":b["external_count"],"missing_ordinals":missing,"changed_sources":changed,"unexpected_sources":extra,
            "scope":"exact selected decoded source inventory; no compiler/configuration identity or execution proof"}

def read(p):
    with p.open("rb") as f:return f.read(MAX_BYTES+1)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("observed",type=Path);p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:r=compare(read(a.approved),read(a.observed),a.require_approved_sha256)
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"source comparison evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
