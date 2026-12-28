"""Actual mock SDK HTTP serialization for raw JSON and legacy schema paths."""
import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from google import genai
from google.genai import types
import httpx2
from jsonschema import Draft202012Validator
from genai_ref_normalize import normalize
from genai_ref_wire_receipt import review,legacy_projection

HERE=Path(__file__).resolve().parent

def sha(raw):return hashlib.sha256(raw).hexdigest()
def raw(d):return json.dumps(d,sort_keys=True).encode()

async def capture(src,mode,asynchronous,contents="fictional",config_only=False):
    observed=[]
    def handler(req):
        assert req.url.host=="fixture.invalid" and req.method=="POST"
        body=json.loads(req.content)
        if config_only:
            from genai_ref_wire_contract import select
            observed.append(select(body["generationConfig"]))
        else:observed.append(body)
        return httpx2.Response(200,json={"candidates":[{"content":{"role":"model","parts":[{"text":"{}"}]},"finishReason":"STOP"}]})
    if mode=="raw_json":
        config=types.GenerateContentConfig(response_mime_type="application/json",response_json_schema=src)
    else:
        schema=src if mode=="legacy_original" else json.loads(normalize(raw(src),sha(raw(src))))
        projected=types.Schema.from_json_schema(json_schema=types.JSONSchema.model_validate(schema))
        if mode=="legacy_reordered":
            projected.property_ordering=list(reversed(sorted(schema["properties"])))
        config=types.GenerateContentConfig(response_mime_type="application/json",response_schema=projected)
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler),trust_env=False) as a:
        with httpx2.Client(transport=httpx2.MockTransport(handler),trust_env=False) as s:
            with genai.Client(api_key="fictional",vertexai=False,http_options=types.HttpOptions(
                    base_url="https://fixture.invalid",httpx_client=s,httpx_async_client=a)) as c:
                args={"model":"gemini-fixture","contents":contents,"config":config}
                if asynchronous:
                    async with c.aio as cli:await cli.models.generate_content(**args)
                else:c.models.generate_content(**args)
    assert len(observed)==1
    return observed[0]

async def replay():
    outcomes=[]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);a=folder/"source.json";b=folder/"captured.json"
        for bound,target,sibling in [("maxLength",3,1),("maxLength",3,5),("minLength",3,5),("minLength",3,1)]:
            src={"type":"object","required":["x"],"properties":{"x":{"$ref":"#/$defs/S",bound:sibling,"description":"local"}},
                 "$defs":{"S":{"type":"string",bound:target,"description":"shared"}}}
            approved=raw(src);a.write_bytes(approved)
            expected=Draft202012Validator(src)
            grid=[{"x":"x"*i} for i in range(7)]+[{},{"x":1}]
            cases={}
            for mode in ("legacy_original","legacy_normalized","raw_json"):
                sync=await capture(src,mode,False);asy=await capture(src,mode,True)
                assert sync==asy
                captured=raw(sync);b.write_bytes(captured)
                r=review(approved,captured,sha(approved))
                assert r["matched"]==(mode!="legacy_original")
                cfg=sync["generationConfig"]
                schema=cfg["responseJsonSchema"] if mode=="raw_json" else legacy_projection(cfg["responseSchema"])
                observed=Draft202012Validator(schema)
                mismatch=sum(expected.is_valid(v)!=observed.is_valid(v) for v in grid)
                assert mismatch==(2 if mode=="legacy_original" and ((bound=="maxLength" and sibling<target) or (bound=="minLength" and sibling>target)) else 0)
                proc=subprocess.run([sys.executable,"-B",str(HERE/"genai_ref_wire_receipt.py"),str(a),str(b),
                                     "--require-approved-sha256",sha(approved)],capture_output=True,timeout=15)
                assert proc.returncode==int(mode=="legacy_original") and json.loads(proc.stdout)==r
                cases[mode]={"path":r["path"],"receipt_matches":r["matched"],"local_assertion_mismatches":mismatch}
            outcomes.append({"bound":bound,"target":target,"sibling":sibling,"cases":cases})
        cmd=[sys.executable,"-B",str(HERE/"genai_ref_wire_receipt.py"),str(a),str(b),"--require-approved-sha256",sha(approved)]
        for label,config in [
            ("both",{"responseMimeType":"application/json","responseSchema":{},"responseJsonSchema":src}),
            ("none",{"responseMimeType":"application/json"}),
            ("wrong_mime",{"responseMimeType":"text/plain","responseJsonSchema":src}),
        ]:
            b.write_bytes(raw({"generationConfig":config}))
            assert subprocess.run(cmd,capture_output=True,timeout=15).returncode==2,label
        assert subprocess.run(cmd[:-1]+["0"*64],capture_output=True,timeout=15).returncode==2
    return {"sdk":genai.__version__,"actual_mock_requests":24,"cases":outcomes,"invalid_controls":4,"network_requests":0}

if __name__=="__main__":print(json.dumps(asyncio.run(replay()),sort_keys=True))
