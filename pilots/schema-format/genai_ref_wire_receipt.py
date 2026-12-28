"""Check the recorded Gemini request schema against an independent approved source."""
import argparse
import hashlib
import json
from pathlib import Path
from tool_argument_gate import decode,read,differences
from genai_ref_normalize import normalize


def legacy_projection(wire):
    # The SDK 3.12.0 mock request exposes legacy enum names and
    # snake_case bounds. Only the explicitly observed subset is admitted.
    if not isinstance(wire,dict) or set(wire)-{"type","properties","required","property_ordering"} or wire.get("type")!="OBJECT":
        raise ValueError("unsupported legacy root")
    props=wire.get("properties")
    if not isinstance(props,dict) or not 1<=len(props)<=64:
        raise ValueError("unsupported legacy properties")
    result={"type":"object","properties":{}}
    if "required" in wire:result["required"]=wire["required"]
    if "property_ordering" in wire:
        order=wire["property_ordering"]
        if not isinstance(order,list) or any(not isinstance(k,str) for k in order) or len(order)!=len(props) or set(order)!=set(props):
            raise ValueError("unsupported explicit property ordering")
        result["propertyOrdering"]=order
    for k,v in props.items():
        if not isinstance(v,dict) or set(v)-{"type","description","title","default","min_length","max_length"} or v.get("type")!="STRING":
            raise ValueError("unsupported legacy assertion")
        p={"type":"string"}
        for field in ("description","title","default"):
            if field in v:p[field]=v[field]
        for source,dest in (("min_length","minLength"),("max_length","maxLength")):
            if source in v:
                if type(v[source])!=int:raise ValueError("unsupported legacy bound type")
                p[dest]=v[source]
        result["properties"][k]=p
    return result


def legacy_expected(source,pin):
    expected=decode(normalize(source,pin))
    if len(expected["properties"])>1:
        # The normalized output sorts keys; native SDK 3.12.0 emits
        # this observed explicit ordering for multiple properties.
        expected["propertyOrdering"]=sorted(expected["properties"])
    return expected


def review(source,request,pin):
    expected=legacy_expected(source,pin)
    wire=decode(request)
    if not isinstance(wire,dict) or not isinstance(wire.get("generationConfig"),dict):
        raise ValueError("captured request generation config required")
    cfg=wire["generationConfig"]
    if cfg.get("responseMimeType")!="application/json":
        raise ValueError("expected explicit JSON response MIME")
    paths=[k for k in ("responseSchema","responseJsonSchema") if k in cfg]
    if len(paths)!=1:raise ValueError("one explicit response schema path required")
    path=paths[0]
    if path=="responseJsonSchema":
        # Raw JSON schema transport must preserve the approved source,
        # not merely a flattened approximation of the assertions.
        diff=differences(decode(source),cfg[path])
    else:
        diff=differences(expected,legacy_projection(cfg[path]))
    return {"matched":not any(diff.values()),"path":path,"differences":diff,
            "approved_sha256":pin,"request_sha256":hashlib.sha256(request).hexdigest(),
            "dispatch_authorized":False,"scope":"selected response schema declaration only; no server enforcement claim"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("request",type=Path)
    p.add_argument("--require-approved-sha256",required=True)
    a=p.parse_args()
    try:r=review(read(a.approved),read(a.request),a.require_approved_sha256)
    except Exception:p.exit(2,"response schema wire qualification unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
