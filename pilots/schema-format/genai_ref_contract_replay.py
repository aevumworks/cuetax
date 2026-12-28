"""Native large-context transport and compact schema-only observation receipts."""
import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from genai_ref_wire_replay import capture
from genai_ref_wire_receipt import review
from genai_ref_wire_contract import encode

HERE=Path(__file__).resolve().parent
def sha(raw):return hashlib.sha256(raw).hexdigest()

async def replay():
    # 32 repeated reference uses with distinct longer fixture annotations.
    src={"type":"object","required":["field00"],"$defs":{"S":{"type":"string","maxLength":5,"description":"shared"}},
         "properties":{f"field{i:02}":{"$ref":"#/$defs/S","maxLength":3,"description":f"field {i}: "+"invented annotation "*45} for i in range(32)}}
    approved=encode(src)
    context="fictional input "*8000
    assert len(context.encode())>65536
    rows=[]
    with TemporaryDirectory() as tmp:
        p=Path(tmp);a=p/"approved.json";a.write_bytes(approved);contract=p/"contract.json"
        cmd=[sys.executable,"-B",str(HERE/"genai_ref_wire_contract.py")]
        save=cmd+["capture",str(a),"--require-source-sha256",sha(approved),"--out",str(contract)]
        q=subprocess.run(save,capture_output=True,timeout=15);assert q.returncode==0,q.stderr
        packed=contract.read_bytes();pin=sha(packed)
        assert len(packed)<len(approved)//20
        for mode in ("raw_json","legacy_normalized","legacy_original","legacy_reordered"):
            sync=await capture(src,mode,False,contents=context,config_only=True)
            asynchronous=await capture(src,mode,True,contents=context,config_only=True)
            assert sync==asynchronous
            cfg=encode(sync)
            assert len(cfg)<65536 and b"fictional input" not in cfg
            raw_review=review(approved,encode({"generationConfig":sync}),sha(approved))
            cfg_path=p/(mode+"-cfg.json");cfg_path.write_bytes(cfg)
            obs_path=p/(mode+"-obs.json")
            seen=subprocess.run(cmd+["observe",str(cfg_path),"--out",str(obs_path)],capture_output=True,timeout=15)
            assert seen.returncode==0
            observed=obs_path.read_bytes()
            assert b"annotation" not in observed and b"fictional input" not in observed
            verify=cmd+["verify",str(contract),str(obs_path),"--require-contract-sha256",pin]
            v=subprocess.run(verify,capture_output=True,timeout=15)
            assert v.returncode==int(mode in ("legacy_original","legacy_reordered"))==int(not raw_review["matched"])
            rows.append({"mode":mode,"direct_match":raw_review["matched"],"compact_exit":v.returncode,
                         "selected_config_bytes":len(cfg),"observation_bytes":len(observed)})
        assert subprocess.run(save,capture_output=True,timeout=15).returncode==2
        assert subprocess.run(verify[:-1]+["0"*64],capture_output=True,timeout=15).returncode==2
        assert a.read_bytes()==approved and contract.read_bytes()==packed
        # Observer refuses prompt-containing envelopes rather than persisting them.
        invalid=p/"invalid.json";invalid.write_bytes(encode({"contents":context,"responseMimeType":"application/json","responseJsonSchema":src}))
        assert subprocess.run(cmd+["observe",str(invalid),"--out",str(p/"bad")],capture_output=True,timeout=15).returncode==2
        return {"actual_mock_requests":8,"source_bytes":len(approved),"contract_bytes":len(packed),"context_bytes":len(context.encode()),
                "cases":rows,"extra_context_refused":True,"wrong_pin_exit":2,"existing_destination_exit":2,"network_requests":0}

if __name__=="__main__":print(json.dumps(asyncio.run(replay()),sort_keys=True))
