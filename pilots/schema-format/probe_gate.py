"""Qualify positive/negative tests differing at one existing JSON value."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
from format_receipt import read,review,FORMATS

def canonical(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)

def isolate(value,pointer):
    if not isinstance(pointer,str) or len(pointer)>1024 or (pointer and not pointer.startswith("/")):
        raise ValueError("invalid pointer")
    if not pointer:return None,value
    clone=deepcopy(value);node=clone
    parts=pointer.split("/")[1:]
    if len(parts)>32:raise ValueError("pointer depth")
    for index,token in enumerate(parts):
        if re.search(r"~(?![01])",token):raise ValueError("invalid escape")
        token=token.replace("~1","/").replace("~0","~")
        if isinstance(node,list):
            if not re.fullmatch(r"0|[1-9][0-9]*",token) or len(token)>8 or int(token)>=len(node):raise ValueError("invalid index")
            token=int(token)
        elif not isinstance(node,dict) or token not in node:raise ValueError("selected value missing")
        if index==len(parts)-1:
            original=node[token];node[token]=None;return clone,original
        node=node[token]
    raise ValueError("invalid pointer")

def qualify(schema,probes):
    if not isinstance(probes,list) or not 1<=len(probes)<=32:raise ValueError("1..32 probes required")
    rows=[]
    for i,p in enumerate(probes,1):
        if not isinstance(p,dict) or set(p)!={"pointer","guard","format","positive","negative"}:raise ValueError("invalid probe fields")
        guard,f=p["guard"],p["format"]
        if guard not in ("format","structure","either") or (guard=="format" and (not isinstance(f,str) or not FORMATS.fullmatch(f))) or (guard!="format" and f is not None):raise ValueError("invalid guard")
        a,original=isolate(p["positive"],p["pointer"]);b,changed=isolate(p["negative"],p["pointer"])
        if canonical(a)!=canonical(b) or canonical(original)==canonical(changed):raise ValueError("probe must differ only at selected existing value")
        if guard=="format" and (not isinstance(original,str) or not isinstance(changed,str)):raise ValueError("format probes require strings")
        positive=review(schema,p["positive"]);negative=review(schema,p["negative"])
        fmt=next((d for d in negative["formats"] if d["format"]==f),None)
        observed=bool(fmt and fmt["registered"] and fmt["checker_failures"])
        if not positive["default_valid"] or not positive["checker_enabled_valid"]:outcome="positive_rejected"
        elif negative["checker_enabled_valid"]:outcome="negative_accepted"
        elif guard=="format" and not negative["default_valid"]:outcome="structural_rejection_confounds_format"
        elif guard=="format" and not observed:outcome="expected_format_failure_not_observed"
        elif guard=="structure" and negative["default_valid"]:outcome="structural_rejection_not_observed"
        else:outcome="pass"
        rows.append({"probe":i,"guard":guard,"expected_format":f,"positive_default_valid":positive["default_valid"],
                     "positive_checked_valid":positive["checker_enabled_valid"],"negative_default_valid":negative["default_valid"],
                     "negative_checked_valid":negative["checker_enabled_valid"],"expected_format_failure_observed":observed,"outcome":outcome})
    return {"scope":"single_existing_json_value_positive_negative_probe","matches":all(r["outcome"]=="pass" for r in rows),"probes":rows}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("schema",type=Path);p.add_argument("probes",type=Path);a=p.parse_args()
    try:
        import jsonschema
        r=qualify(read(a.schema),read(a.probes))
    except ImportError:p.exit(2,"optional jsonschema dependency required\n")
    except (OSError,ValueError,TypeError,RecursionError,jsonschema.SchemaError):p.exit(2,"probe contract unavailable\n")
    print(json.dumps(r,indent=2));return int(not r["matches"])

if __name__=="__main__":raise SystemExit(main())
