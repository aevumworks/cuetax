"""Actual Gemini Schema.from_json_schema vs Draft 2020-12 direct-ref assertions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from google import genai
from google.genai import types
from jsonschema import Draft202012Validator

HERE=Path(__file__).resolve().parent


def sha(raw):return hashlib.sha256(raw).hexdigest()
def raw(doc):return json.dumps(doc,sort_keys=True).encode()
def project(doc):
    native=types.Schema.from_json_schema(json_schema=types.JSONSchema.model_validate(doc))
    result=native.model_dump(exclude_none=True,by_alias=True,mode="json")
    return result

def validator_projection(doc):
    # Explicit narrow conversion from SDK Type enum names to JSON Schema
    # names for the observed object/string subset only.
    out=dict(doc);out["type"]=out["type"].lower()
    out["properties"]={k:{**v,"type":v["type"].lower()} for k,v in out["properties"].items()}
    Draft202012Validator.check_schema(out)
    return Draft202012Validator(out)


def replay():
    cases=[]
    with TemporaryDirectory() as tmp:
        p=Path(tmp);source=p/"source.json"
        for label,bound,target_value,use_value in [
            ("max_tighter_use","maxLength",3,1),
            ("max_looser_use","maxLength",3,5),
            ("min_tighter_use","minLength",3,5),
            ("min_looser_use","minLength",3,1),
        ]:
            target={"type":"string",bound:target_value,"description":"shared"}
            use={"$ref":"#/$defs/S",bound:use_value,"description":"local","title":"Local","default":"x"}
            src={"type":"object","properties":{"x":use},"required":["x"],"$defs":{"S":target}}
            source.write_bytes(raw(src))
            baseline=project(src)
            merged={**target,**{k:v for k,v in use.items() if k!="$ref"}}
            naive=project({"type":"object","properties":{"x":merged},"required":["x"]})
            dest=p/(label+".json")
            q=subprocess.run([sys.executable,"-B",str(HERE/"genai_ref_normalize.py"),str(source),
                              "--require-source-sha256",sha(source.read_bytes()),"--out",str(dest)],capture_output=True,timeout=15)
            assert q.returncode==0,q.stderr
            normalized=project(json.loads(dest.read_bytes()))
            expected=Draft202012Validator(src)
            grid=[{"x":"x"*n} for n in range(7)]+[{},{"x":1}]
            verdicts=[expected.is_valid(v) for v in grid]
            diffs={}
            for name,observed in (("baseline",baseline),("naive",naive),("normalized",normalized)):
                v=validator_projection(observed)
                diffs[name]=sum(v.is_valid(x)!=answer for x,answer in zip(grid,verdicts))
            assert diffs["normalized"]==0
            assert diffs["baseline"]+diffs["naive"]==2
            assert baseline["properties"]["x"]["description"]=="shared"
            assert all(normalized["properties"]["x"][k]==use[k] for k in ("description","title","default"))
            cases.append({"case":label,"probes":len(grid),"mismatches":diffs,
                          "native_lost_use_annotations":True,"qualified_use_annotations":True})
        shared={"type":"object","properties":{"home":{"$ref":"#/$defs/S","description":"home"},
                  "work":{"$ref":"#/$defs/S","description":"work"}},"$defs":{"S":{"type":"string","description":"shared"}}}
        source.write_bytes(raw(shared));out=p/"shared.json"
        cmd=[sys.executable,"-B",str(HERE/"genai_ref_normalize.py"),str(source),
             "--require-source-sha256",sha(source.read_bytes()),"--out",str(out)]
        assert subprocess.run(cmd,capture_output=True,timeout=15).returncode==0
        candidate=project(json.loads(out.read_bytes()))
        assert [candidate["properties"][k]["description"] for k in ("home","work")]==["home","work"]
        before=out.read_bytes()
        assert subprocess.run(cmd,capture_output=True,timeout=15).returncode==2 and out.read_bytes()==before
        wrong=cmd.copy();wrong[wrong.index(sha(source.read_bytes()))]="0"*64;wrong[-1]=str(p/"wrong-pin")
        assert subprocess.run(wrong,capture_output=True,timeout=15).returncode==2 and not (p/"wrong-pin").exists()
        invalid=[
            {"$ref":"#/$defs/S","pattern":"x"},
            {"$ref":"https://fixture.invalid/S"},
            {"$ref":"#/$defs/S","minLength":4},
        ]
        for i,use in enumerate(invalid):
            src={"type":"object","properties":{"x":use},"$defs":{"S":{"type":"string","maxLength":3}}}
            source.write_bytes(raw(src));out=p/f"invalid{i}"
            q=subprocess.run([sys.executable,"-B",str(HERE/"genai_ref_normalize.py"),str(source),
                              "--require-source-sha256",sha(source.read_bytes()),"--out",str(out)],capture_output=True,timeout=15)
            assert q.returncode==2 and not out.exists()
        return {"sdk":genai.__version__,"cases":cases,"unsupported_cases_refused":len(invalid),
                "total_probes":sum(c["probes"] for c in cases),"distinct_use_annotations":2,
                "wrong_pin_exit":2,"existing_destination_exit":2,"network_requests":0}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
