import hashlib,json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys
ROOT=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x).hexdigest()
def trial():
    previous=b"## Prior\n"+b"x"*44174
    candidates={"full":previous+b"\n\n## Candidate\n\n"+("界"*2000).encode()+b"\n",
                "compact":previous+b"\n\n## Candidate\n\n"+("界"*1000).encode()+b"\n",
                "unchanged":previous}
    out={}
    with TemporaryDirectory() as tmp:
        root=Path(tmp);prior=root/"prior.md";prior.write_bytes(previous);folder=root/"variants";folder.mkdir();plan=root/"plan.json"
        for k,v in candidates.items():(folder/(k+".txt")).write_bytes(v)
        def run(name,budget,selected,code=0,include=list(candidates),bad_pin=False):
            data={"prior_sha256":sha(previous),"max_memory_bytes":budget,"candidates":[{"id":k,"priority":3-i,"sha256":sha(candidates[k])} for i,k in enumerate(include)]}
            raw=json.dumps(data,sort_keys=True).encode();plan.write_bytes(raw)
            q=subprocess.run([sys.executable,"-S","-B",str(ROOT/"review.py"),str(plan),str(prior),str(folder),"--require-plan-sha256","0"*64 if bad_pin else sha(raw)],capture_output=True,timeout=10)
            assert q.returncode==code,(name,q.returncode,q.stderr)
            r=json.loads(q.stdout) if q.stdout else None
            assert (r is None or r["selected"]==selected)
            out[name]={"exit":code,"selected":selected}
            if r:return r
        r=run("bounded_select_compact",49152,"compact");assert r["remaining_prior_headroom"]==4969 and r["candidates"][0]["bytes"]>49152
        run("full_fits",60000,"full")
        run("unchanged_explicit",44183,"unchanged")
        run("no_approved_fit",44182,None,1)
        run("no_automatic_unchanged_fallback",44183,None,1,["full","compact"])
        run("wrong_pin",49152,None,2,bad_pin=True)
        (folder/"compact.txt").write_bytes(b"tampered")
        run("candidate_substitution",49152,None,2)
        (folder/"compact.txt").write_bytes(candidates["compact"])
        assert prior.read_bytes()==previous and all((folder/(k+".txt")).read_bytes()==v for k,v in candidates.items())
    return {"checks":len(out),"prior_bytes":len(previous),"cases":out,"unchanged_inputs":True}
if __name__=="__main__":print(json.dumps(trial(),sort_keys=True,indent=2))
