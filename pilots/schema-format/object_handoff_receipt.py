"""Qualify object schemas against accepted and reserialized native Pydantic payloads."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from math import isfinite

from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError, create_model

from coercion_receipt import TYPES, loads, same_value

FIELD_TYPES={**TYPES,"nullable-string":str|None,"nullable-number":float|None,"nullable-boolean":bool|None}
DUMPS={"default":{},"unset":{"exclude_unset":True},"none":{"exclude_none":True},
       "defaults":{"exclude_defaults":True}}
NAME=re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")


def scalar(x):
    return (x is None or type(x)==bool or (type(x)==str and len(x)<=4096) or
            (type(x)==int and x.bit_length()<=256) or (type(x)==float and isfinite(x)))


def build(spec,extra):
    if not isinstance(spec,dict) or not 1<=len(spec)<=64 or extra not in ("ignore","allow","forbid"):
        raise ValueError("invalid fields or extra policy")
    fields={}
    for name, rule in spec.items():
        if (not isinstance(name,str) or not NAME.fullmatch(name) or name.startswith("model_")
                or hasattr(BaseModel,name) or not isinstance(rule,dict)
                or set(rule) not in ({"type","required"},{"type","default"})
                or rule["type"] not in FIELD_TYPES):
            raise ValueError("unsupported field declaration")
        typ=FIELD_TYPES[rule["type"]]
        if "required" in rule:
            if rule["required"] is not True:raise ValueError("explicit true required")
            default=...
        else:
            default=rule["default"]
            if not scalar(default):raise ValueError("bounded scalar default required")
            validated=TypeAdapter(typ).validate_python(default,strict=True)
            if not same_value(default,validated):raise ValueError("default changes value")
        fields[name]=(typ,default)
    return create_model("HandoffPayload",__config__=ConfigDict(extra=extra,validate_default=True),**fields)


def compare(spec,cases,extra,target,dump,require_schema=False,require_preservation=False,require_no_added=False):
    if target not in ("lax","strict") or dump not in DUMPS or not isinstance(cases,list) or not 1<=len(cases)<=64:
        raise ValueError("invalid target, dump policy or case count")
    model=build(spec,extra)
    schema=model.model_json_schema()
    Draft202012Validator.check_schema(schema)
    validator=Draft202012Validator(schema)
    rows=[]
    for ordinal,case in enumerate(cases,1):
        if not isinstance(case,dict) or set(case)!={"json","expected_valid"} or type(case["expected_valid"]) is not bool:
            raise ValueError("invalid case")
        raw=case["json"]
        if not isinstance(raw,str) or len(raw.encode("utf-8"))>4096:raise ValueError("case byte budget")
        x=loads(raw)
        if not isinstance(x,dict) or len(x)>64 or any(not scalar(v) for v in x.values()):
            raise ValueError("bounded flat object required")
        schema_ok=validator.is_valid(x)
        try:
            instance=model.model_validate_json(raw,strict=target=="strict")
        except ValidationError:
            accepted=False;outputs={}
        else:
            accepted=True;outputs={}
            for name,flags in DUMPS.items():
                y=instance.model_dump(mode="json",**flags)
                missing=len(x.keys()-y.keys());added=len(y.keys()-x.keys())
                changed=sum(not same_value(x[k],y[k]) for k in x.keys()&y.keys())
                finite=all(scalar(v) for v in y.values())
                outputs[name]={"schema_accepted":finite and validator.is_valid(y),
                               "missing":missing,"added":added,"changed":changed,
                               "required_missing":len(set(schema.get("required",[]))-y.keys()),
                               "finite_bounded":finite}
        selected=outputs.get(dump)
        matched=(accepted==case["expected_valid"] and
                 (not accepted or ((not require_schema or (schema_ok and selected["schema_accepted"]))
                 and (not require_preservation or not (selected["missing"] or selected["changed"]))
                 and (not require_no_added or not selected["added"]))))
        rows.append({"ordinal":ordinal,"schema_input_accepted":schema_ok,"native_accepted":accepted,
                     "expected_valid":case["expected_valid"],"dumps":outputs,"matched":matched})
    canonical=json.dumps(schema,sort_keys=True,separators=(",",":")).encode()
    return {"schema_sha256":hashlib.sha256(canonical).hexdigest(),"extra":extra,"target":target,
            "selected_dump":dump,"require_schema":require_schema,"require_preservation":require_preservation,
            "require_no_added":require_no_added,"matched":all(r["matched"] for r in rows),"rows":rows}


def read(path):
    with path.open("rb") as stream:data=stream.read(1024*1024+1)
    if len(data)>1024*1024:raise ValueError("file byte budget")
    return loads(data.decode("utf-8"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("fields",type=Path);p.add_argument("cases",type=Path)
    p.add_argument("--extra",choices=("ignore","allow","forbid"),required=True)
    p.add_argument("--target",choices=("lax","strict"),required=True)
    p.add_argument("--dump",choices=sorted(DUMPS),required=True)
    p.add_argument("--require-schema",action="store_true")
    p.add_argument("--require-preservation",action="store_true")
    p.add_argument("--require-no-added",action="store_true")
    a=p.parse_args()
    try:result=compare(read(a.fields),read(a.cases),a.extra,a.target,a.dump,
                       a.require_schema,a.require_preservation,a.require_no_added)
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError):
        p.exit(2,"object handoff qualification unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":raise SystemExit(main())
