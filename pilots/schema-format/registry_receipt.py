"""Resolve explicitly pinned local direct-reference resources; never fetch URLs."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from referencing import Registry
from referencing.jsonschema import DRAFT202012
from tool_argument_gate import decode, read, schema_guard, ExactValidator, differences

URI=re.compile(r"https://[A-Za-z0-9.-]+/[A-Za-z0-9_./-]{1,200}\Z")
HEX=re.compile(r"[0-9a-f]{64}\Z")


def validated(root_raw,registry_raw,args_raw,root_pin,registry_pin,parsed_raw=None):
    if not HEX.fullmatch(root_pin) or not HEX.fullmatch(registry_pin):raise ValueError("invalid pin")
    rh=hashlib.sha256(root_raw).hexdigest();gh=hashlib.sha256(registry_raw).hexdigest()
    if rh!=root_pin or gh!=registry_pin:raise ValueError("independent schema or registry pin mismatch")
    root=decode(root_raw);docs=decode(registry_raw)
    if not isinstance(root,dict) or "$defs" in root or "$id" in root or not isinstance(root.get("properties"),dict):
        raise ValueError("direct property references only")
    if not isinstance(docs,dict) or not 1<=len(docs)<=32 or any(not URI.fullmatch(u) for u in docs):
        raise ValueError("bounded explicit resource URI map")
    # Expand *only for schema guard*. The validation itself uses the
    # unchanged original schema and native local Registry resolution.
    expanded=dict(root);props=dict(root["properties"]);expanded["properties"]=props
    referenced=set()
    for name,guard in props.items():
        if isinstance(guard,dict) and "$ref" in guard:
            if set(guard)!={"$ref"} or not isinstance(guard["$ref"],str) or guard["$ref"] not in docs:
                raise ValueError("unavailable or unsupported direct resource")
            uri=guard["$ref"];referenced.add(uri);props[name]=docs[uri]
    if referenced!=set(docs):raise ValueError("registry must equal the explicit referenced set")
    schema_guard(expanded) # rejects arbitrary nested refs, identifiers, patterns, etc.
    ExactValidator.check_schema(root)
    ExactValidator.check_schema(expanded)
    registry=Registry().with_resources((u,DRAFT202012.create_resource(doc)) for u,doc in docs.items())
    args=decode(args_raw)
    validator=ExactValidator(root,registry=registry)
    accepted=isinstance(args,dict) and validator.is_valid(args)
    result={"matched":accepted,"root_sha256":rh,"registry_sha256":gh,"resource_count":len(docs),
            "arguments_valid":accepted,"dispatch_authorized":False}
    if parsed_raw is not None:
        parsed=decode(parsed_raw)
        valid=isinstance(parsed,dict) and validator.is_valid(parsed)
        diff=differences(args,parsed)
        result.update(parsed_valid=valid,differences=diff,
                      matched=accepted and valid and not any(diff.values()))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path);p.add_argument("registry",type=Path);p.add_argument("arguments",type=Path)
    p.add_argument("--require-root-sha256",required=True);p.add_argument("--require-registry-sha256",required=True)
    p.add_argument("--parsed",type=Path,help="JSON emitted by the local receiver before dispatch")
    a=p.parse_args()
    try:r=validated(read(a.root),read(a.registry),read(a.arguments),a.require_root_sha256,a.require_registry_sha256,read(a.parsed) if a.parsed else None)
    except Exception:p.exit(2,"local registry qualification unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
