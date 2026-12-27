"""Compare generated scalar JSON Schema with native Pydantic JSON validation."""
import argparse
import json
from math import isfinite
from pathlib import Path

from jsonschema import Draft202012Validator
from pydantic import TypeAdapter, ValidationError

TYPES={"integer":int,"number":float,"boolean":bool,"string":str,"nullable-integer":int|None}


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("duplicate JSON member")
        result[key]=value
    return result


def reject_constant(_):
    raise ValueError("nonfinite JSON")


def loads(raw):
    return json.loads(raw,object_pairs_hook=unique,parse_constant=reject_constant)


def input_value(raw):
    if not isinstance(raw,str) or len(raw.encode("utf-8"))>4096:
        raise ValueError("bounded JSON scalar required")
    value=loads(raw)
    if isinstance(value,float) and not isfinite(value):
        raise ValueError("nonfinite number")
    if isinstance(value,int) and not isinstance(value,bool) and value.bit_length()>256:
        raise ValueError("integer budget")
    if isinstance(value,(dict,list)) and value:
        raise ValueError("only scalar or empty container probe supported")
    return value


def kind(x):
    return "null" if x is None else type(x).__name__


def same_value(x,y):
    # JSON has one numeric kind; bool is explicitly not a number.
    if type(x) in (int,float) and type(y) in (int,float):
        return x==y and (type(y)!=float or isfinite(y))
    return type(x) is type(y) and x==y


def compare(kind_name,cases,target,require_agreement=False,require_value_preservation=False):
    if kind_name not in TYPES or target not in ("lax","strict") or not isinstance(cases,list) or not 1<=len(cases)<=64:
        raise ValueError("invalid type, target or bounded case count")
    adapter=TypeAdapter(TYPES[kind_name])
    schema=adapter.json_schema()
    Draft202012Validator.check_schema(schema)
    validator=Draft202012Validator(schema)
    rows=[]
    for ordinal,case in enumerate(cases,1):
        if not isinstance(case,dict) or set(case)!={"json","expected_valid"} or type(case["expected_valid"]) is not bool:
            raise ValueError("explicit JSON text and boolean expectation required")
        raw=case["json"];x=input_value(raw)
        schema_ok=validator.is_valid(x)
        outcomes={}
        for mode in ("lax","strict"):
            try:
                validated=adapter.validate_json(raw,strict=(mode=="strict"))
            except ValidationError:
                outcomes[mode]={"accepted":False,"output_kind":None,"value_preserved":None}
            else:
                outcomes[mode]={"accepted":True,"output_kind":kind(validated),
                                "value_preserved":same_value(x,validated)}
        selected=outcomes[target]
        matched=(selected["accepted"]==case["expected_valid"]
                 and (not require_agreement or schema_ok==selected["accepted"])
                 and (not require_value_preservation or not selected["accepted"] or selected["value_preserved"]))
        rows.append({"ordinal":ordinal,"input_kind":kind(x),"schema_accepted":schema_ok,
                     **outcomes,"expected_valid":case["expected_valid"],"matched":matched})
    return {"type":kind_name,"schema":schema,"target":target,"matched":all(r["matched"] for r in rows),
            "require_agreement":require_agreement,"require_value_preservation":require_value_preservation,
            "schema_lax_disagreements":sum(r["schema_accepted"]!=r["lax"]["accepted"] for r in rows),
            "schema_strict_disagreements":sum(r["schema_accepted"]!=r["strict"]["accepted"] for r in rows),
            "rows":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cases",type=Path)
    p.add_argument("--type",choices=sorted(TYPES),required=True)
    p.add_argument("--target",choices=("lax","strict"),required=True)
    p.add_argument("--require-agreement",action="store_true")
    p.add_argument("--require-value-preservation",action="store_true")
    a=p.parse_args()
    try:
        with a.cases.open("rb") as f:raw=f.read(1024*1024+1)
        if len(raw)>1024*1024:raise ValueError("probe byte budget")
        result=compare(a.type,loads(raw.decode("utf-8")),a.target,
                       a.require_agreement,a.require_value_preservation)
    except (ValueError,OSError,UnicodeError,RecursionError):
        p.exit(2,"coercion qualification unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":raise SystemExit(main())
