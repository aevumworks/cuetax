"""Read-only comparison against an approved explicit patterned-map policy."""
import argparse,hashlib,json,re
from pathlib import Path
from pattern_map_schema import PATTERNS,VALUES
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path):
    with Path(path).open("rb") as f:raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError("input byte budget")
    return raw
def pairs(lst):
    d={}
    for k,v in lst:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def constant(_):raise ValueError("nonfinite")
def decode(raw):return json.loads(raw.decode("utf8"),object_pairs_hook=pairs,parse_constant=constant)
def keys(x,expected):
    if type(x) is not dict or set(x)!=set(expected):raise ValueError("unexpected fields")
def roster(rows):
    if type(rows) is not list or not 1<=len(rows)<=128:raise ValueError("invalid roster")
    out={}
    for row in rows:
        if type(row) is not dict:raise ValueError("invalid row")
        k=row.get("id")
        if type(k) is not str or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}",k) or k in out:raise ValueError("invalid ID")
        out[k]=row
    return out
def review(plan_raw,pin,candidate_raw):
    if not re.fullmatch(r"[a-f0-9]{64}",pin) or sha(plan_raw)!=pin:raise ValueError("unapproved plan")
    p,c=decode(plan_raw),decode(candidate_raw);keys(p,("schema","cases"));keys(c,("schema","plan_sha256","cases"))
    if p["schema"]!="pattern-map-plan-v1" or c["schema"]!="pattern-map-capture-v1" or c["plan_sha256"]!=pin:raise ValueError("stale/invalid")
    a,b=roster(p["cases"]),roster(c["cases"])
    if set(a)!=set(b):raise ValueError("roster mismatch")
    rows=[]
    for k,p in sorted(a.items()):
        keys(p,("id","pattern","value_type","min_length","max_length"));keys(b[k],("id","result"))
        pat,typ=p["pattern"],p["value_type"]
        if type(pat) is not str or pat not in PATTERNS or type(typ) is not str or typ not in VALUES:raise ValueError("unsupported approved policy")
        names={"pattern":pat}
        for field,target in (("min_length","minLength"),("max_length","maxLength")):
            n=p[field]
            if n is not None:
                if type(n) is not int or not 0<=n<=10000:raise ValueError("invalid length")
                names[target]=n
        if names.get("minLength",0)>names.get("maxLength",10000):raise ValueError("impossible lengths")
        want={"type":"object","patternProperties":{pat:{"type":typ}},"propertyNames":names,"additionalProperties":False}
        received=b[k]["result"]
        if type(received) is not dict:raise ValueError("schema object required")
        # Canonical JSON comparison distinguishes booleans from integers.
        eq=lambda x,y:json.dumps(x,sort_keys=True,separators=(",",":"))==json.dumps(y,sort_keys=True,separators=(",",":"))
        checks={field:field in received and eq(received[field],v) for field,v in want.items()}
        checks["exact_fields"]=set(received)==set(want)
        rows.append({"id":k,"checks":checks,"matches":all(checks.values())})
    return {"cases":len(rows),"matches":sum(r["matches"] for r in rows),"rows":rows,"plan_sha256":pin,"candidate_sha256":sha(candidate_raw)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("candidate");p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),a.require_plan_sha256,read(a.candidate))
    except (ValueError,OSError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(r["cases"]!=r["matches"])
if __name__=="__main__":raise SystemExit(main())
