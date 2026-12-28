"""Fictional complete-line retention gates, no model or memory writes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x).hexdigest()
def trial():
    anchor="必须保留：批准记录\n".encode()
    prior=b"## Record\n"+anchor+b"optional note\n"
    variants={"drops":b"## Record\nshort\n","duplicates":b"## Record\n"+anchor+anchor,
              "quoted_inline":b"## Record\nexcerpt "+anchor,"missing_final_lf":b"## Record\n"+anchor[:-1],"retains":b"## Record\n"+anchor,
              "large":prior+b"x"*100}
    begin=prior.index(anchor);req={"offset":begin,"size":len(anchor),"sha256":sha(anchor)}
    results={}
    with TemporaryDirectory() as tmp:
        root=Path(tmp);p=root/"prior";p.write_bytes(prior);v=root/"variants";v.mkdir();plan=root/"plan"
        for k,x in variants.items():(v/(k+".txt")).write_bytes(x)
        def run(name,ids,ranges,expected,code):
            doc={"prior_sha256":sha(prior),"max_memory_bytes":100,"required_ranges":ranges,"candidates":[{"id":k,"priority":len(ids)-i,"sha256":sha(variants[k])} for i,k in enumerate(ids)]}
            raw=json.dumps(doc,sort_keys=True).encode();plan.write_bytes(raw)
            q=subprocess.run([sys.executable,"-S","-B",str(ROOT/"review.py"),str(plan),str(p),str(v),"--require-plan-sha256",sha(raw)],capture_output=True,timeout=10)
            assert q.returncode==code,(name,q.returncode,q.stderr)
            r=json.loads(q.stdout) if q.stdout else None
            if r:assert r["selected"]==expected
            results[name]={"exit":code,"selected":expected}
            return r
        r=run("lower_priority_exact_retainer",list(variants),[req],"retains",0)
        rows={x["id"]:x for x in r["candidates"]}
        assert rows["drops"]["fits"] and rows["drops"]["missing_required_ordinals"]==[0]
        assert rows["duplicates"]["duplicate_required_ordinals"]==[0]
        assert rows["quoted_inline"]["missing_required_ordinals"]==[0]
        assert rows["missing_final_lf"]["missing_required_ordinals"]==[0]
        assert not rows["large"]["fits"] and not rows["large"]["missing_required_ordinals"]
        run("no_qualified_candidate",["drops","duplicates","quoted_inline","missing_final_lf","large"],[req],None,1)
        run("byte_only_policy_distinct",["drops","retains"],[],"drops",0)
        run("bad_anchor_pin",["retains"],[{**req,"sha256":"0"*64}],None,2)
        run("partial_utf8_line",["retains"],[{"offset":begin+1,"size":len(anchor)-1,"sha256":sha(anchor[1:])}],None,2)
        run("repeated_range",["retains"],[req,req],None,2)
        assert p.read_bytes()==prior and all((v/(k+".txt")).read_bytes()==x for k,x in variants.items())
    return {"checks":len(results),"prior_bytes":len(prior),"anchor_bytes":len(anchor),"cases":results,"unchanged_inputs":True}
if __name__=="__main__":print(json.dumps(trial(),sort_keys=True,indent=2))
