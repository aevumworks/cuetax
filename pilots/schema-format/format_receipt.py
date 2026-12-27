"""Audit actual registered Draft202012 formats and observed checker calls."""
import argparse
from collections import Counter
import importlib.metadata
import json
import math
from pathlib import Path
import re

MAX_BYTES=1024*1024
DRAFT="https://json-schema.org/draft/2020-12/schema"
FORMATS=re.compile(r"[A-Za-z0-9_.-]{1,80}\Z")
SINGLE={"additionalProperties","unevaluatedProperties","items","unevaluatedItems","contains",
        "propertyNames","not","if","then","else"}
LIST={"allOf","anyOf","oneOf","prefixItems"}
MAPPING={"properties","dependentSchemas","$defs"}
SCALAR={"$schema","title","description","default","examples","deprecated","readOnly","writeOnly",
        "$comment","type","enum","const","format","multipleOf","maximum","exclusiveMaximum","minimum",
        "exclusiveMinimum","maxLength","minLength","maxItems","minItems","uniqueItems","maxContains",
        "minContains","maxProperties","minProperties","required","dependentRequired"}

def read(path):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON member")
            d[k]=v
        return d
    def reject(_):raise ValueError("nonfinite JSON number")
    def finite_float(token):
        value=float(token)
        if not math.isfinite(value):raise ValueError("nonfinite numeric projection")
        return value
    with path.open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("byte budget")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject,parse_float=finite_float)

def declarations(schema):
    formats=Counter();nodes=0
    def visit(node,depth):
        nonlocal nodes
        nodes+=1
        if nodes>10000 or depth>32:raise ValueError("schema budget")
        if type(node) is bool:return
        if not isinstance(node,dict) or set(node)-SCALAR-SINGLE-LIST-MAPPING:
            raise ValueError("unsupported schema keyword")
        if "$schema" in node and node["$schema"]!=DRAFT:
            raise ValueError("unsupported dialect")
        if "format" in node:
            f=node["format"]
            if not isinstance(f,str) or not FORMATS.fullmatch(f):raise ValueError("unsupported format spelling")
            formats[f]+=1
        for k in SINGLE&node.keys():visit(node[k],depth+1)
        for k in LIST&node.keys():
            if not isinstance(node[k],list):raise ValueError("invalid subschema list")
            for item in node[k]:visit(item,depth+1)
        for k in MAPPING&node.keys():
            if not isinstance(node[k],dict):raise ValueError("invalid subschema mapping")
            for item in node[k].values():visit(item,depth+1)
    visit(schema,0)
    return formats

def review(schema, instance):
    import jsonschema
    from jsonschema import Draft202012Validator,FormatChecker
    declared=declarations(schema)
    Draft202012Validator.check_schema(schema)
    class TraceChecker(FormatChecker):
        def __init__(self):
            super().__init__()
            self.checkers=dict(Draft202012Validator.FORMAT_CHECKER.checkers)
            self.calls=Counter();self.string_calls=Counter();self.failures=Counter()
        def check(self,value,format):
            self.calls[format]+=1
            if isinstance(value,str):self.string_calls[format]+=1
            try:return super().check(value,format)
            except jsonschema.FormatError:
                self.failures[format]+=1
                raise
    checker=TraceChecker()
    # Consume validation errors without serializing instance values or error messages.
    normal_errors=sum(1 for _ in Draft202012Validator(schema).iter_errors(instance))
    checked_errors=sum(1 for _ in Draft202012Validator(schema,format_checker=checker).iter_errors(instance))
    details=[]
    for name,count in sorted(declared.items()):
        details.append({"format":name,"declarations":count,"registered":name in checker.checkers,
                        "calls":checker.calls[name],"string_calls":checker.string_calls[name],
                        "checker_failures":checker.failures[name]})
    return {"scope":"local_draft202012_format_registration_and_calls",
            "jsonschema":importlib.metadata.version("jsonschema"),
            "default_valid":not normal_errors,"checker_enabled_valid":not checked_errors,
            "all_declared_formats_registered":all(d["registered"] for d in details),
            "formats":details}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("schema",type=Path);p.add_argument("instance",type=Path)
    p.add_argument("--require-known-formats",action="store_true")
    a=p.parse_args()
    try:
        import jsonschema
        result=review(read(a.schema),read(a.instance))
    except ImportError:p.exit(2,"optional jsonschema dependency required\n")
    except (OSError,ValueError,TypeError,RecursionError,jsonschema.SchemaError):
        p.exit(2,"format review unavailable\n")
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(not result["checker_enabled_valid"] or
               (a.require_known_formats and not result["all_declared_formats_registered"]))

if __name__=="__main__":raise SystemExit(main())
