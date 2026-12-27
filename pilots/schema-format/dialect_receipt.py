"""Replay approved schema cases against two explicit local JSON Schema dialects."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import re

from format_receipt import read

DIALECTS={"draft7":"http://json-schema.org/draft-07/schema#",
          "2020-12":"https://json-schema.org/draft/2020-12/schema"}
REF=re.compile(r"#/(definitions|\$defs)/([A-Za-z0-9_-]{1,80})\Z")
SINGLE={"items","additionalProperties","unevaluatedProperties","contains","not","if","then","else"}
LIST={"allOf","anyOf","oneOf","prefixItems"}
MAP={"properties","definitions","$defs"}
SCALAR={"$schema","title","description","type","required","dependentRequired","dependencies",
        "const","enum","minLength","maxLength","minItems","maxItems","minimum","maximum",
        "minProperties","maxProperties","uniqueItems","$ref"}


def guard(schema):
    """Closed, trusted subset: no external resources, nested dialect IDs or cycles."""
    if not isinstance(schema,dict):
        raise ValueError("expected object schema")
    declared=schema.get("$schema")
    if "$schema" in schema and declared not in DIALECTS.values():
        raise ValueError("unknown dialect")
    refs=[]
    nodes=0
    def visit(node,depth,in_definition=False):
        nonlocal nodes
        nodes+=1
        if depth>20 or nodes>1000:raise ValueError("schema budget")
        if type(node)is bool:return
        if not isinstance(node,dict) or node.keys()-SINGLE-LIST-MAP-SCALAR:
            raise ValueError("unsupported keyword")
        if depth and node.keys()&{"$schema","definitions","$defs"}:
            raise ValueError("nested declaration")
        if "$ref" in node:
            if in_definition or not isinstance(node["$ref"],str):
                raise ValueError("unsupported chained reference")
            match=REF.fullmatch(node["$ref"])
            if not match:raise ValueError("local root definition reference required")
            refs.append(match.groups())
        # Draft 7 dependencies can also contain schemas: refuse that branch.
        if "dependencies" in node:
            dep=node["dependencies"]
            if not isinstance(dep,dict) or any(not isinstance(v,list) or
                any(not isinstance(x,str) for x in v) for v in dep.values()):
                raise ValueError("requires property-only dependencies")
        for k in SINGLE&node.keys():visit(node[k],depth+1,in_definition)
        for k in LIST&node.keys():
            if not isinstance(node[k],list) or len(node[k])>16:raise ValueError("list budget")
            for child in node[k]:visit(child,depth+1,in_definition)
        for k in MAP&node.keys():
            if not isinstance(node[k],dict):raise ValueError("invalid mapping")
            for child in node[k].values():visit(child,depth+1,in_definition or k!="properties")
    visit(schema,0)
    for group,key in refs:
        if key not in schema.get(group,{}):raise ValueError("missing local definition")
    return declared


def review(schema,cases,target):
    from jsonschema import Draft7Validator,Draft202012Validator,SchemaError
    from referencing import Registry
    classes={"draft7":Draft7Validator,"2020-12":Draft202012Validator}
    if target not in classes:raise ValueError("unknown target")
    decl=guard(schema)
    if not isinstance(cases,list) or not 1<=len(cases)<=64:
        raise ValueError("expected 1–64 approved cases")
    for case in cases:
        if not isinstance(case,dict) or set(case)!={"instance","expected_valid"} or type(case["expected_valid"])is not bool:
            raise ValueError("invalid approved case")
    # Deliberately vary only the root dialect selection.
    body={k:v for k,v in schema.items() if k!="$schema"}
    by_dialect={}
    for name,cls in classes.items():
        try:cls.check_schema(body)
        except SchemaError:
            by_dialect[name]=None
            continue
        validator=cls(body,registry=Registry())
        by_dialect[name]=[validator.is_valid(c["instance"]) for c in cases]
    rows=[]
    for i,case in enumerate(cases):
        verdicts={k:None if v is None else v[i] for k,v in by_dialect.items()}
        rows.append({"case":i+1,"expected_valid":case["expected_valid"],"verdicts":verdicts})
    drift=[r["case"] for r in rows if None not in r["verdicts"].values()
           and r["verdicts"]["draft7"]!=r["verdicts"]["2020-12"]]
    target_pass=by_dialect[target] is not None and all(r["verdicts"][target]==r["expected_valid"] for r in rows)
    agreement=all(v is not None for v in by_dialect.values()) and not drift
    return {"jsonschema":version("jsonschema"),"declared_dialect":next((k for k,v in DIALECTS.items() if v==decl),None),
            "target":target,"declaration_compatible":decl is None or decl==DIALECTS[target],
            "schema_valid_by_dialect":{k:v is not None for k,v in by_dialect.items()},
            "target_cases_match":target_pass,"dialects_agree":agreement,"disagreement_case_ordinals":drift,"cases":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("schema",type=Path);p.add_argument("cases",type=Path)
    p.add_argument("--target",choices=list(DIALECTS),required=True)
    p.add_argument("--require-agreement",action="store_true")
    a=p.parse_args()
    try:r=review(read(a.schema),read(a.cases),a.target)
    except Exception:
        p.exit(2,"dialect review unavailable\n")
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(not(r["target_cases_match"] and r["declaration_compatible"] and
                   (not a.require_agreement or r["dialects_agree"])))


if __name__=="__main__":raise SystemExit(main())
