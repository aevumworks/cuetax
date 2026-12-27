"""Compose pinned local schema resource maps without silent URI precedence."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from registry_receipt import URI,HEX
from tool_argument_gate import decode,read,schema_guard,ExactValidator,MAX_BYTES


def canonical(value):
    # Preserve exact decimal representation from decode; refuse any
    # lossy conversion to Python float or JavaScript Number.
    if type(value) is Decimal:return str(value)
    if type(value) in (str,int,bool,type(None)):return json.dumps(value,ensure_ascii=False,separators=(",",":"))
    if isinstance(value,list):return "["+",".join(canonical(x) for x in value)+"]"
    if isinstance(value,dict):return "{"+",".join(canonical(k)+":"+canonical(value[k]) for k in sorted(value))+"}"
    raise ValueError("unsupported value")


def compose(parts,out):
    if not 1<=len(parts)<=16:raise ValueError("bounded explicit resource-map roster")
    resources={};conflicts=set();duplicates=set();source_hashes=[]
    for raw,pin in parts:
        if not isinstance(pin,str) or not HEX.fullmatch(pin) or hashlib.sha256(raw).hexdigest()!=pin:
            raise ValueError("resource map pin mismatch")
        source_hashes.append(pin)
        docs=decode(raw)
        if not isinstance(docs,dict) or not 1<=len(docs)<=32:
            raise ValueError("bounded resource map required")
        for uri,schema in docs.items():
            if not URI.fullmatch(uri):raise ValueError("invalid resource identifier")
            # Same limited no-ref resource syntax that receiver accepts.
            wrapper={"type":"object","properties":{"resource":schema}}
            schema_guard(wrapper);ExactValidator.check_schema(wrapper)
            encoded=canonical(schema)
            if uri in resources:
                if resources[uri]!=encoded:conflicts.add(uri)
                else:duplicates.add(uri)
            else:resources[uri]=encoded
        if len(resources)>32:raise ValueError("resource roster budget")
    result={"matches":not conflicts,"conflict_uris":sorted(conflicts),
            "identical_duplicate_uris":sorted(duplicates),"resource_count":len(resources),
            "source_sha256":sorted(source_hashes),"registry_sha256":None,"output_created":False,
            "dispatch_authorized":False}
    if conflicts:return result
    # Serialize the validated exact resource values in deterministic
    # URI order. This creates a new derived registry, not old bytes.
    raw=("{"+",".join(canonical(uri)+":"+resources[uri] for uri in sorted(resources))+"}\n").encode("utf8")
    if len(raw)>MAX_BYTES:raise ValueError("derived registry exceeds byte budget")
    decode(raw)
    with Path(out).open("xb") as f:f.write(raw)
    result.update({"registry_sha256":hashlib.sha256(raw).hexdigest(),"output_created":True})
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--part",type=Path,action="append",required=True)
    p.add_argument("--require-part-sha256",action="append",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    try:
        if len(a.part)!=len(a.require_part_sha256):raise ValueError("one pin per admitted map")
        r=compose([(read(path),pin) for path,pin in zip(a.part,a.require_part_sha256)],a.out)
    except Exception:p.exit(2,"registry composition unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])
if __name__=="__main__":raise SystemExit(main())
