"""Actual local snapshot reader with explicit approval; no agent or shell."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from receipt import sha
from reader import ApprovedReader

def main():
    with TemporaryDirectory() as d:
        p=Path(d)/"fixture.bin";p.write_bytes(bytes(range(256)));source=p.read_bytes()
        c={"source_sha256":sha(source),"start":0,"end":256,"max_calls":8,"max_zero_gain_streak":2,"max_total_return_bytes":512,"max_requests":12}
        raw=json.dumps(c).encode()
        def create():return ApprovedReader(raw,source,sha(raw))
        cases=[]
        for name,plan in (
            ("pages",[(0,64),(64,64),(128,64),(192,64)]),
            ("micro_progress",[(i,1) for i in range(16)]),
            ("repeat_then_recover",[(0,64)]*4+[(64,64),(128,64),(192,64)]),
            ("byte_budget",[(0,256),(0,256),(0,256)]),
            ("outside",[(255,2),(0,256)]),
        ):
            r=create();verdicts=[]
            for off,n in plan:
                v,b=r.read(off,n)
                if v=="admitted":assert b==source[off:off+n]
                else:assert not b
                verdicts.append(v)
            cases.append({"case":name,"verdicts":verdicts,"status":r.status()})
        assert cases[0]["status"]["complete"]
        assert cases[1]["status"]["calls"]==8 and cases[1]["status"]["requests"]==12
        assert cases[1]["verdicts"][8:12]==["call_budget"]*4 and cases[1]["verdicts"][12:]==["request_budget"]*4
        assert cases[2]["verdicts"][3]=="no_progress_budget" and cases[2]["status"]["complete"]
        assert cases[3]["verdicts"][-1]=="return_byte_budget" and cases[3]["status"]["returned_bytes"]==512
        assert cases[4]["verdicts"][0]=="outside_range" and cases[4]["status"]["complete"]
        assert p.read_bytes()==source
        print(json.dumps(cases,sort_keys=True))
if __name__=="__main__":main()
