"""Run all Python pilot tests in separate processes and report actual coverage."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from pilot_source_receipt import review as review_sources, MANIFEST as SOURCE_MANIFEST

ROOT=Path(__file__).resolve().parent
ROSTER=ROOT/"pilot-test-roster.json"
REPORT_PREFIX="CUE_TEST_SUMMARY "
RUNNER=r"""
import json,sys,unittest,os
expected_cache=sys.argv[1] if len(sys.argv)==2 else None
fresh_cache=bool(expected_cache and sys.pycache_prefix==expected_cache and
                 sys.dont_write_bytecode and os.path.isdir(expected_cache) and not os.listdir(expected_cache))
# This guard is executable even when Python strips assert statements.
# Refuse before discovery/import under a different assertion policy.
if sys.flags.optimize!=0 or not __debug__ or (expected_cache is not None and not fresh_cache):
    print("CUE_TEST_SUMMARY "+json.dumps({
        "tests":0,"skipped":0,"failures":0,"errors":0,"successful":False,
        "events":{},"optimization":sys.flags.optimize,"assertions_enabled":__debug__,
        "fresh_cache":fresh_cache}))
    sys.exit(2)
from collections import Counter,defaultdict
class Result(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.events=defaultdict(Counter)
    def startTest(self,test):
        self.events[test.id()]["started"]+=1
        super().startTest(test)
    def addSuccess(self,test):
        self.events[test.id()]["passed"]+=1
        super().addSuccess(test)
    def addSkip(self,test,reason):
        self.events[test.id()]["skipped"]+=1
        super().addSkip(test,reason)
    def addExpectedFailure(self,test,err):
        self.events[test.id()]["expected_failure"]+=1
        super().addExpectedFailure(test,err)
    def addUnexpectedSuccess(self,test):
        self.events[test.id()]["unexpected_success"]+=1
        super().addUnexpectedSuccess(test)
    def addFailure(self,test,err):
        self.events[test.id()]["failed"]+=1
        super().addFailure(test,err)
    def addError(self,test,err):
        self.events[test.id()]["error"]+=1
        super().addError(test,err)
suite=unittest.defaultTestLoader.discover(".")
result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
print("CUE_TEST_SUMMARY "+json.dumps({
    "tests":result.testsRun,"skipped":len(result.skipped),
    "failures":len(result.failures),"errors":len(result.errors),
    "successful":result.wasSuccessful(),"events":result.events,
    "optimization":sys.flags.optimize,"assertions_enabled":__debug__,
    "fresh_cache":bool(fresh_cache and sys.pycache_prefix==expected_cache and
                       sys.dont_write_bytecode and not os.listdir(expected_cache))}))
sys.exit(0 if result.testsRun and result.wasSuccessful() else 1)
"""


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate JSON member")
        result[k]=v
    return result


def load_roster(path,expected_sha256=None):
    with Path(path).open("rb") as f:raw=f.read(256*1024+1)
    if not raw or len(raw)>256*1024:raise ValueError("roster byte budget")
    digest=hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest!=expected_sha256:
        raise ValueError("approved roster hash mismatch")
    data=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if not isinstance(data,dict) or not data:raise ValueError("empty roster")
    for pilot,names in data.items():
        if (not isinstance(pilot,str) or not pilot.startswith("pilots/") or not isinstance(names,list)
            or not names or any(not isinstance(n,str) or not n.strip() for n in names)
            or len(names)!=len(set(names))):
            raise ValueError("invalid pilot roster")
    return data,digest


def qualify(summary, required, *, require_no_skips=False, require_fresh_cache=False):
    """A count is only a cross-check; actual exact test identity and status decide."""
    events=summary.get("events",{})
    if not isinstance(events,dict):raise ValueError("invalid event inventory")
    failed=[]
    for test_id in sorted(set(required)|events.keys()):
        state=events.get(test_id,{})
        if not isinstance(state,dict) or any(type(n) is not int or n<=0 for n in state.values()):
            raise ValueError("invalid event counts")
        if test_id in required and state=={"started":1,"passed":1}:continue
        if test_id in required and state=={"started":1,"skipped":1} and not require_no_skips:continue
        failed.append({"test_id":test_id,"events":state})
    count_matches=sum(row.get("started",0) for row in events.values())==summary["tests"]
    runtime_matches=(type(summary.get("optimization")) is int and summary["optimization"]==0 and
                     summary.get("assertions_enabled") is True)
    cache_matches=summary.get("fresh_cache") is True
    return {"matched":bool(runtime_matches and (cache_matches or not require_fresh_cache) and summary["tests"] and summary["successful"] and count_matches and not failed
                            and not (require_no_skips and summary["skipped"])),
            "required_tests":len(required),"started_count_matches":count_matches,"bad_test_events":failed,
            "runtime_matches":runtime_matches,"fresh_cache":cache_matches,"unexpected_tests":sorted(events.keys()-set(required))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--require-no-skips",action="store_true",
                   help="fail if any pilot test was skipped (requires optional tools)")
    p.add_argument("--roster",type=Path,default=ROSTER,help="independently retained approved test IDs")
    p.add_argument("--require-roster-sha256",help="independently approved exact roster bytes")
    p.add_argument("--source-manifest",type=Path,default=SOURCE_MANIFEST,help="independently approved exact pilot test file bytes")
    p.add_argument("--require-source-manifest-sha256",help="independently approved source manifest bytes")
    args=p.parse_args()
    if sys.flags.optimize!=0 or not __debug__:
        print(json.dumps({"matched":False,"reason":"optimized verifier runtime",
                          "optimization":sys.flags.optimize,"assertions_enabled":__debug__,"pilots":[]},indent=2))
        return 2
    try:source_receipt=review_sources(ROOT,args.source_manifest,args.require_source_manifest_sha256)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"Approved pilot test source unavailable.\n")
    if not source_receipt["matched"]:
        print(json.dumps({"matched":False,"test_sources":source_receipt,"pilots":[]},indent=2))
        return 1
    directories=sorted({f.parent for f in (ROOT/"pilots").rglob("test_*.py")})
    if not directories:
        p.exit(2,"No Python pilot tests found.\n")
    try:roster,roster_sha=load_roster(args.roster,args.require_roster_sha256)
    except (OSError,ValueError,TypeError):p.exit(2,"Approved pilot roster unavailable.\n")
    missing = sorted(set(roster)-{d.relative_to(ROOT).as_posix() for d in directories})
    passed=not missing
    reports=[{"pilot":name,"status":"missing_required_pilot"} for name in missing]
    for directory in directories:
        name=directory.relative_to(ROOT).as_posix()
        # -B alone only prevents writes. A fresh external prefix prevents
        # source-backed imports from reading existing repository pyc caches.
        with TemporaryDirectory(prefix="cuetax-pilot-cache-") as cache:
            proc=subprocess.run([sys.executable,"-B","-X",f"pycache_prefix={cache}","-c",RUNNER,cache],
                                cwd=directory,capture_output=True,text=True)
        print(f"== {name} ==\n{proc.stderr}",end="",flush=True)
        lines=[s[len(REPORT_PREFIX):] for s in proc.stdout.splitlines()
               if s.startswith(REPORT_PREFIX)]
        if len(lines)!=1:
            reports.append({"pilot":name,"status":"missing_test_summary","exit":proc.returncode})
            passed=False
            continue
        try:
            r=json.loads(lines[0],object_pairs_hook=unique)
            q=qualify(r,roster.get(name,[]),require_no_skips=args.require_no_skips,require_fresh_cache=True)
        except (ValueError,TypeError,KeyError):
            reports.append({"pilot":name,"status":"invalid_test_summary"})
            passed=False
            continue
        reports.append({"pilot":name,**{k:v for k,v in r.items() if k!="events"},**q})
        if proc.returncode or not q["matched"]:passed=False
    print(json.dumps({"pilots":reports,"matched":passed,"require_no_skips":args.require_no_skips,"roster_sha256":roster_sha,"test_sources":source_receipt},indent=2))
    return int(not passed)


if __name__=="__main__":
    raise SystemExit(main())
