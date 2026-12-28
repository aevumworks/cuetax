"""Finite schema-admission vs actual parser acceptance comparison."""
import argparse
import hashlib
import json
from pathlib import Path

def audit(raw):
    from jsonschema import Draft7Validator
    if not isinstance(raw,dict) or not isinstance(raw.get("records"),list) or len(raw["records"])>1000:
        raise ValueError("bounded fixture observations required")
    rows=[];seen=set()
    for record in raw["records"]:
        fixture,helper=record.get("fixture"),record.get("helper")
        if not isinstance(fixture,str) or not isinstance(helper,str) or (fixture,helper) in seen:
            raise ValueError("invalid or duplicate fixture/helper")
        seen.add((fixture,helper))
        if "construction_error" in record:
            if set(record)!={"fixture","helper","construction_error"}:
                raise ValueError("ambiguous construction result")
            rows.append({"fixture":fixture,"helper":helper,"construction_error":record["construction_error"]})
            continue
        schema=record.get("schema");probes=record.get("probes")
        if not isinstance(schema,dict) or not isinstance(probes,list) or not 1<=len(probes)<=1000:
            raise ValueError("missing schema or probe roster")
        Draft7Validator.check_schema(schema)
        validator=Draft7Validator(schema)
        unsafe=[];narrow=[];both=[];ids=set()
        for probe in probes:
            if set(probe)!={"id","value","parser_accepts"} or not isinstance(probe["id"],str) or probe["id"] in ids or type(probe["parser_accepts"]) is not bool:
                raise ValueError("invalid or duplicate probe")
            ids.add(probe["id"])
            accepted=validator.is_valid(probe["value"])
            parsed=probe["parser_accepts"]
            if accepted and not parsed:unsafe.append(probe["id"])
            if parsed and not accepted:narrow.append(probe["id"])
            if accepted and parsed:both.append(probe["id"])
        rows.append({"fixture":fixture,"helper":helper,"schema_sha256":hashlib.sha256(json.dumps(schema,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
                     "schema_allows_parser_rejects":unsafe,"parser_allows_schema_rejects":narrow,
                     "both_accept":both,"probe_count":len(probes)})
    return {"openai":raw["openai"],"zod":raw["zod"],"rows":rows,
            "schema_allows_parser_rejects_count":sum(len(r.get("schema_allows_parser_rejects",[])) for r in rows),
            "construction_errors":sum("construction_error" in r for r in rows),"actual_mock_parse":raw["wire"]}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("observations",type=Path)
    a=p.parse_args()
    print(json.dumps(audit(json.loads(a.observations.read_text())),indent=2,sort_keys=True))
