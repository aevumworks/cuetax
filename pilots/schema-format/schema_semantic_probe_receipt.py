"""Qualify a bounded captured schema against an independently pinned probe roster."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from decimal import InvalidOperation

from jsonschema import SchemaError
from referencing import Registry
from tool_argument_gate import decode, schema_guard, ExactValidator, differences, read, SINGLE, LIST, MAP

LEGACY_REF = re.compile(r"#/definitions/([A-Za-z0-9_-]{1,80})\Z")
MAX_CASES = 64


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def project(schema):
    if not isinstance(schema, dict):
        raise ValueError("schema object required")
    # Legacy Pydantic emits a root definitions alias in the captured
    # strict request. Translate only simple local references within
    # known schema positions. Do not rewrite defaults or example data.
    if "definitions" not in schema:
        schema_guard(schema)
        return schema, "draft202012_local_subset"
    if "$defs" in schema or "$schema" in schema or not isinstance(schema["definitions"],dict):
        raise ValueError("ambiguous or explicitly different schema dialect")
    result=deepcopy(schema)
    result["$defs"]=result.pop("definitions")
    def visit(node):
        if type(node) is bool:return
        if not isinstance(node,dict):raise ValueError("unsupported legacy schema")
        if "$ref" in node:
            # Draft-07 reference siblings may not have the same semantics.
            # The observed legacy form is a bare direct reference only.
            if set(node)!={"$ref"} or not isinstance(node["$ref"],str):
                raise ValueError("legacy reference siblings unavailable")
            m=LEGACY_REF.fullmatch(node["$ref"])
            if not m:raise ValueError("simple legacy local reference required")
            node["$ref"]="#/$defs/"+m.group(1)
        for key in SINGLE&node.keys():visit(node[key])
        for key in LIST&node.keys():
            if not isinstance(node[key],list):raise ValueError("invalid branches")
            for child in node[key]:visit(child)
        for key in MAP&node.keys():
            if not isinstance(node[key],dict):raise ValueError("invalid schema map")
            for child in node[key].values():visit(child)
    visit(result)
    schema_guard(result)
    return result,"legacy_definitions_alias_local_subset"


def review(schema_raw, probes_raw, pin):
    if not isinstance(pin,str) or not re.fullmatch(r"[a-f0-9]{64}",pin) or sha(probes_raw)!=pin:
        raise ValueError("probe roster pin")
    roster=decode(probes_raw)
    if not isinstance(roster,dict) or set(roster)!={"cases"} or not isinstance(roster["cases"],list) or not 2<=len(roster["cases"])<=MAX_CASES:
        raise ValueError("bounded explicit probe roster required")
    cases=roster["cases"]
    seen=[]
    for c in cases:
        if not isinstance(c,dict) or set(c)!={"instance","expected_valid"} or type(c["expected_valid"]) is not bool or not isinstance(c["instance"],dict):
            raise ValueError("explicit object probe and boolean verdict required")
        if any(not any(differences(v,c["instance"]).values()) for v in seen):
            raise ValueError("duplicate probe instance")
        seen.append(c["instance"])
    if {c["expected_valid"] for c in cases}!={False,True}:
        raise ValueError("positive and negative controls required")
    schema,mode=project(decode(schema_raw))
    ExactValidator.check_schema(schema)
    validator=ExactValidator(schema,registry=Registry())
    rows=[]
    for i,c in enumerate(cases,1):
        actual=validator.is_valid(c["instance"])
        rows.append({"case":i,"expected_valid":c["expected_valid"],"observed_valid":actual,"matched":actual==c["expected_valid"]})
    return {"matched":all(r["matched"] for r in rows),"approved_probe_sha256":pin,
            "captured_schema_sha256":sha(schema_raw),"schema_projection":mode,
            "probe_count":len(rows),"matched_count":sum(r["matched"] for r in rows),
            "probes":rows,"scope":"finite local schema probe verdicts only; not schema equivalence or provider enforcement"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("schema",type=Path);p.add_argument("probes",type=Path)
    p.add_argument("--require-probe-sha256",required=True)
    a=p.parse_args()
    try:r=review(read(a.schema),read(a.probes),a.require_probe_sha256)
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError,InvalidOperation,SchemaError):
        p.exit(2,"schema semantic probe evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
