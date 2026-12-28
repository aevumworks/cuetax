"""Actual Pydantic object-field annotations, sync/async Gemini wire controls."""
import asyncio
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from google import genai
from pydantic import BaseModel,Field,__version__ as pydantic_version
from genai_ref_wire_replay import capture
from genai_ref_annotation_review import review,canonical

HERE=Path(__file__).resolve().parent
def raw(x):return canonical(x).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
class Address(BaseModel):
    """Shared address."""
    city:str
class Input(BaseModel):
    home:Address=Field(description="Home address",title="Home",default=Address(city="Paris"))
    work:Address=Field(description="Work address",title="Work",default=Address(city="Rome"))

async def replay():
    src=Input.model_json_schema();approved=raw(src);pin=sha(approved)
    # Fixture-only expansion: this model has no sibling assertions; not a general ref resolver.
    expanded=copy.deepcopy(src);expanded.pop("$defs")
    for name,use in src["properties"].items():
        assert set(use)=={"$ref","description","title","default"}
        expanded["properties"][name]={**src["$defs"]["Address"],**{k:v for k,v in use.items() if k!="$ref"}}
    rows=[]
    with TemporaryDirectory() as d:
        a=Path(d)/"approved.json";b=Path(d)/"observed.json";a.write_bytes(approved)
        cmd=[sys.executable,"-S","-B",str(HERE/"genai_ref_annotation_review.py"),str(a),str(b),"--require-approved-sha256",pin]
        for mode,doc in (("legacy_original",src),("raw_json",src),("fixture_expanded",expanded)):
            wire_mode="legacy_original" if mode=="fixture_expanded" else mode
            sync=await capture(doc,wire_mode,False,config_only=True);asy=await capture(doc,wire_mode,True,config_only=True)
            assert sync==asy
            payload=raw(sync);b.write_bytes(payload);result=review(approved,payload,pin)
            pr=subprocess.run(cmd,capture_output=True,timeout=15)
            assert json.loads(pr.stdout)==result
            assert pr.returncode==int(mode=="legacy_original")
            assert result["checked"]==6 and result["matched"]==(mode!="legacy_original")
            if mode=="legacy_original":assert (result["missing"],result["changed"])==(4,2)
            rows.append({"mode":mode,"checked":result["checked"],"missing":result["missing"],"changed":result["changed"]})
        # Independent negative check: moving otherwise valid annotations between fields is detected.
        wrong=copy.deepcopy(sync);p=wrong["responseSchema"]["properties"]
        p["home"]["default"],p["work"]["default"]=p["work"]["default"],p["home"]["default"]
        b.write_bytes(raw(wrong));pr=subprocess.run(cmd,capture_output=True,timeout=15)
        assert pr.returncode==1 and json.loads(pr.stdout)["changed"]==2
        for bad in ({**wrong,"contents":"not a schema-only observation"},{"responseMimeType":"application/json"}):
            b.write_bytes(raw(bad));assert subprocess.run(cmd,capture_output=True,timeout=15).returncode==2
        for unsupported in (b'{"responseMimeType":"application/json","responseMimeType":"application/json"}',
                            raw(sync).replace(b'"Paris"',b'1.0')):
            b.write_bytes(unsupported)
            assert subprocess.run(cmd,capture_output=True,timeout=15).returncode==2
        b.write_bytes(raw(sync));assert subprocess.run(cmd[:-1]+["0"*64],capture_output=True,timeout=15).returncode==2
        assert a.read_bytes()==approved
        return {"sdk":genai.__version__,"pydantic":pydantic_version,"actual_mock_requests":6,
                "cases":rows,"swapped_defaults_detected":2,"refused_controls":5,"network_requests":0}
if __name__=="__main__":print(json.dumps(asyncio.run(replay()),sort_keys=True))
