"""Review explicit annotations on direct referenced object properties, not assertions."""
import argparse
import hashlib
import json
from pathlib import Path
import re
MAX_BYTES=64*1024
def pairs(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError("duplicate member")
        result[k]=v
    return result
def reject(_):raise ValueError("floating or nonfinite number outside annotation subset")
def integer(text):
    if len(text)>160:raise ValueError("integer budget")
    return int(text)
def decode(raw):
    if len(raw)>MAX_BYTES:raise ValueError("input budget")
    obj=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_float=reject,parse_constant=reject,parse_int=integer)
    stack=[(obj,0)];count=0
    while stack:
        x,depth=stack.pop();count+=1
        if count>4096 or depth>24:raise ValueError("tree budget")
        if isinstance(x,dict):stack.extend((v,depth+1) for v in x.values())
        if isinstance(x,list):stack.extend((v,depth+1) for v in x)
    return obj
def read(path):
    with path.open("rb") as f:return f.read(MAX_BYTES+1)

ANN=("default","description","title")
REF=re.compile(r"#/\$defs/([A-Za-z0-9_-]{1,80})\Z")
def canonical(x):
    return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def review(source,config,pin):
    if hashlib.sha256(source).hexdigest()!=pin:raise ValueError("approved pin")
    src=decode(source);cfg=decode(config)
    if not isinstance(src,dict) or src.get("type")!="object":raise ValueError("root object")
    props,defs=src.get("properties"),src.get("$defs")
    if not isinstance(props,dict) or not 1<=len(props)<=64 or not isinstance(defs,dict) or not 1<=len(defs)<=64:
        raise ValueError("direct reference roster")
    if not isinstance(cfg,dict) or cfg.get("responseMimeType")!="application/json":raise ValueError("selected schema config")
    paths=[k for k in ("responseSchema","responseJsonSchema") if k in cfg]
    if len(paths)!=1 or set(cfg)!={"responseMimeType",paths[0]}:raise ValueError("schema-only config")
    path=paths[0];wire=cfg[path]
    if not isinstance(wire,dict) or not isinstance(wire.get("properties"),dict):raise ValueError("wire properties")
    bad=[];missing=0;changed=0;count=0
    for name,use in sorted(props.items()):
        if not isinstance(use,dict) or not isinstance(use.get("$ref"),str):raise ValueError("direct reference required")
        m=REF.fullmatch(use["$ref"]);target=defs.get(m.group(1)) if m else None
        if not isinstance(target,dict) or target.get("type")!="object":raise ValueError("local object definition")
        selected=[k for k in ANN if k in use]
        if not selected:raise ValueError("explicit use annotations required")
        actual=wire["properties"].get(name)
        for k in selected:
            count+=1
            if not isinstance(actual,dict) or k not in actual:
                missing+=1;bad.append({"property":name,"annotation":k,"kind":"missing"})
            elif canonical(actual[k])!=canonical(use[k]):
                changed+=1;bad.append({"property":name,"annotation":k,"kind":"changed"})
    return {"matched":not bad,"path":path,"checked":count,"missing":missing,"changed":changed,"differences":bad,
            "approved_sha256":pin,"config_sha256":hashlib.sha256(config).hexdigest(),
            "scope":"explicit direct object-reference use annotations only; not schema assertion equivalence or server enforcement","dispatch_authorized":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("config",type=Path)
    p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.approved),read(a.config),a.require_approved_sha256)
    except (ValueError,TypeError,KeyError,OSError,RecursionError):p.exit(2,"annotation evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
