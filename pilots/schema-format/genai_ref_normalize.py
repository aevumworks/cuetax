"""Normalize a closed direct-string-reference subset before Gemini Schema conversion."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from tool_argument_gate import decode,read,ExactValidator,MAX_BYTES

REF=re.compile(r"#/\$defs/([A-Za-z0-9_-]{1,80})\Z")
HEX=re.compile(r"[a-f0-9]{64}\Z")
ANN={"description","title","default"}
BOUNDS={"minLength","maxLength"}


def fields(schema,keys):
    if not isinstance(schema,dict) or set(schema)-keys:
        raise ValueError("unsupported schema assertion or annotation")
    for k in ANN&schema.keys():
        if not isinstance(schema[k],str) or len(schema[k])>4096:
            raise ValueError("only bounded string annotations")
    for k in BOUNDS&schema.keys():
        if type(schema[k])!=int or not 0<=schema[k]<=100000:
            raise ValueError("bounded integer string lengths required")


def normalize(raw,pin):
    if not HEX.fullmatch(pin) or hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError("independent schema pin mismatch")
    src=decode(raw)
    fields(src,{"type","properties","$defs","required","$schema"})
    if src.get("type")!="object" or src.get("$schema","https://json-schema.org/draft/2020-12/schema")!="https://json-schema.org/draft/2020-12/schema":
        raise ValueError("explicit Draft 2020-12 root object required")
    props,defs=src.get("properties"),src.get("$defs")
    if not isinstance(props,dict) or not isinstance(defs,dict) or not 1<=len(props)<=64 or not 1<=len(defs)<=64:
        raise ValueError("bounded direct reference roster")
    required=src.get("required",[])
    if not isinstance(required,list) or any(not isinstance(k,str) or k not in props for k in required) or len(set(required))!=len(required):
        raise ValueError("explicit valid required roster")
    for target in defs.values():
        fields(target,{"type"}|ANN|BOUNDS)
        if target.get("type")!="string" or target.get("minLength",0)>target.get("maxLength",100000):
            raise ValueError("nonempty bounded string definition required")
    out={"type":"object","properties":{}}
    if "required" in src:out["required"]=required
    used=set()
    for name,use in props.items():
        fields(use,{"$ref"}|ANN|BOUNDS)
        if not isinstance(use.get("$ref"),str):raise ValueError("direct references only")
        m=REF.fullmatch(use["$ref"])
        if not m or m.group(1) not in defs:raise ValueError("unknown or unsupported local reference")
        key=m.group(1);used.add(key);target=defs[key]
        merged=dict(target)
        # The use-site annotation choice is an explicit projection policy;
        # assertions are conjunctive, never blindly overwritten.
        for k in ANN&use.keys():merged[k]=use[k]
        if "minLength" in use:merged["minLength"]=max(target.get("minLength",0),use["minLength"])
        if "maxLength" in use:merged["maxLength"]=min(target.get("maxLength",100000),use["maxLength"])
        if merged.get("minLength",0)>merged.get("maxLength",100000):
            raise ValueError("empty intersection is outside projection subset")
        out["properties"][name]=merged
    if used!=set(defs):raise ValueError("unused definitions outside explicit roster")
    ExactValidator.check_schema(src);ExactValidator.check_schema(out)
    payload=(json.dumps(out,sort_keys=True,ensure_ascii=True,separators=(",",":"))+"\n").encode()
    if len(payload)>MAX_BYTES:raise ValueError("output budget")
    return payload


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("--require-source-sha256",required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    try:
        output=normalize(read(a.source),a.require_source_sha256)
        with a.out.open("xb") as stream:stream.write(output)
    except Exception:p.exit(2,"direct-reference normalization unavailable\n")
    print(json.dumps({"output_sha256":hashlib.sha256(output).hexdigest(),"output_bytes":len(output),
                      "dispatch_authorized":False},sort_keys=True))
    return 0
if __name__=="__main__":raise SystemExit(main())
