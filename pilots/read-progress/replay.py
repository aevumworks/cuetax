"""Actual local file reads; no agent, tool execution or private source."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from receipt import receipt,sha

def main():
    data=bytes(range(256))
    c=json.dumps({"source_sha256":sha(data),"start":0,"end":256,"max_calls":8,"max_zero_gain_streak":2}).encode()
    rows=[]
    with TemporaryDirectory() as d:
        p=Path(d)/"fixture.bin";p.write_bytes(data)
        contract=Path(d)/"contract.json";contract.write_bytes(c)
        observation=Path(d)/"observed.json"
        plans={
            "whole":[(0,256)],
            "page64":[(x,64) for x in range(0,256,64)],
            "byte_scan":[(x,1) for x in range(256)],
            "duplicate_page":[(0,64)]*4+[(64,64),(128,64),(192,64)],
            "overlap_useful":[(0,128),(64,128),(128,128)],
            "partial":[(0,64),(64,64)],
            "bad_digest":[(0,256)],
            "truncated_trace":[(0,256)],
        }
        for name,plan in plans.items():
            observed=[]
            for x,n in plan:
                with p.open("rb") as f:f.seek(x);out=f.read(n)
                observed.append({"offset":x,"length":len(out),"sha256":sha(out)})
            if name=="bad_digest":observed[0]["sha256"]="0"*64
            o=json.dumps({"trace_complete":name!="truncated_trace","reads":observed}).encode()
            result=receipt(c,data,o,sha(c))
            observation.write_bytes(o)
            run=subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("receipt.py")),str(contract),str(p),str(observation),"--require-contract-sha256",sha(c)],capture_output=True)
            assert run.returncode=={"matched":0,"differs":1,"unverified":2}[result["status"]] and json.loads(run.stdout)==result
            rows.append({"case":name,**result})
        assert p.read_bytes()==data and contract.read_bytes()==c
        wrong=subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("receipt.py")),str(contract),str(p),str(observation),"--require-contract-sha256","0"*64],capture_output=True)
        assert wrong.returncode==2
    assert [x["status"] for x in rows]==["matched","matched","differs","differs","matched","differs","unverified","unverified"]
    assert rows[2]["covered_bytes"]==256 and rows[2]["first_budget_violation_call"]==9
    assert rows[3]["first_budget_violation_call"]==4
    print(json.dumps(rows,sort_keys=True))
if __name__=="__main__":main()
