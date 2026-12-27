"""Actual pinned jsonschema two-dialect positive/negative control replay."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from dialect_receipt import DIALECTS, review

# The expected verdicts were selected from the two standards before execution.
FIXTURES=[
    ("ref_sibling",{"definitions":{"s":{"type":"string"}},"$ref":"#/definitions/s","maxLength":3},"abc","abcd","2020-12",True),
    ("dependentRequired",{"type":"object","dependentRequired":{"a":["b"]}},{"a":1,"b":2},{"a":1},"2020-12",True),
    ("prefixItems",{"type":"array","prefixItems":[{"type":"integer"}]},[1],["x"],"2020-12",True),
    ("unevaluatedProperties",{"type":"object","allOf":[{"properties":{"a":{"type":"integer"}}}],"unevaluatedProperties":False},{"a":1},{"a":1,"b":2},"2020-12",True),
    ("dependencies",{"type":"object","dependencies":{"a":["b"]}},{"a":1,"b":2},{"a":1},"draft7",True),
    ("required_control",{"type":"object","required":["a"]},{"a":1},{},"2020-12",False),
]

def replay():
    out={}
    with TemporaryDirectory() as tmp:
        root=Path(tmp);s=root/"schema.json";c=root/"cases.json"
        for name,body,positive,negative,target,drift in FIXTURES:
            schema={"$schema":DIALECTS[target],**body}
            cases=[{"instance":positive,"expected_valid":True},{"instance":negative,"expected_valid":False}]
            r=review(schema,cases,target)
            assert all(r["schema_valid_by_dialect"].values()),name
            assert r["target_cases_match"] and r["declaration_compatible"],name
            assert r["disagreement_case_ordinals"]==([2] if drift else []),name
            assert all(r["cases"][0]["verdicts"].values()),name
            other=next(x for x in DIALECTS if x!=target)
            assert r["cases"][1]["verdicts"][other] is drift,name
            s.write_text(json.dumps(schema),encoding="utf-8")
            c.write_text(json.dumps(cases),encoding="utf-8")
            cmd=[sys.executable,str(Path(__file__).with_name("dialect_receipt.py")),str(s),str(c),"--target",target]
            for extra,code in (([],0),(["--require-agreement"],int(drift))):
                p=subprocess.run(cmd+extra,capture_output=True,text=True,timeout=20)
                assert p.returncode==code and json.loads(p.stdout)==r
            out[name]={"target":target,"cases":r["cases"],"disagreement":r["disagreement_case_ordinals"]}
        for bad in ({"$schema":"https://example.invalid/schema"},{"$ref":"https://example.invalid/schema"},
                    {"definitions":{"s":{"$ref":"#/definitions/s"}},"$ref":"#/definitions/s"},
                    {"properties":{"x":{"$id":"https://example.invalid/x"}}}):
            s.write_text(json.dumps(bad),encoding="utf-8")
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
            assert p.returncode==2 and not p.stdout and "example.invalid" not in p.stderr
        # Explicitly incompatible target, even when both case outcomes agree.
        s.write_text(json.dumps({"$schema":DIALECTS["draft7"],"required":["a"]}),encoding="utf-8")
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
        assert p.returncode==1 and json.loads(p.stdout)["declaration_compatible"] is False
    return {"jsonschema":r["jsonschema"],"fixtures":out,"invalid_scope_controls":4,
            "incompatible_declaration_controls":1}


if __name__=="__main__":
    result=replay()
    expected=Path(__file__).with_name("observed-dialects.json")
    if expected.exists():assert json.loads(expected.read_text(encoding="utf-8"))==result
    print(json.dumps(result,indent=2,sort_keys=True))
