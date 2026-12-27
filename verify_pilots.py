"""Run all Python pilot tests in separate processes and report actual coverage."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
REQUIRED_MINIMUM = {
    "pilots/ablation-threshold": 16,
    "pilots/ast-read-boundaries": 4,
    "pilots/go-command-scope": 1,
    "pilots/inventory": 6,
    "pilots/navigation-labels": 14,
    "pilots/python-entrypoints": 2,
    "pilots/python-fences": 5,
    "pilots/python-floor": 2,
    "pilots/python-spans": 14,
    "pilots/release-context": 12,
    "pilots/shell-fences": 5,
}
REPORT_PREFIX="CUE_TEST_SUMMARY "
RUNNER=r"""
import json,sys,unittest
suite=unittest.defaultTestLoader.discover(".")
result=unittest.TextTestRunner(verbosity=2).run(suite)
print("CUE_TEST_SUMMARY "+json.dumps({
    "tests":result.testsRun,"skipped":len(result.skipped),
    "failures":len(result.failures),"errors":len(result.errors),
    "successful":result.wasSuccessful()}))
sys.exit(0 if result.testsRun and result.wasSuccessful() else 1)
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--require-no-skips",action="store_true",
                   help="fail if any pilot test was skipped (requires optional tools)")
    args=p.parse_args()
    directories=sorted({f.parent for f in (ROOT/"pilots").rglob("test_*.py")})
    if not directories:
        p.exit(2,"No Python pilot tests found.\n")
    missing = sorted(set(REQUIRED_MINIMUM)-{d.relative_to(ROOT).as_posix() for d in directories})
    passed=not missing
    reports=[{"pilot":name,"status":"missing_required_pilot"} for name in missing]
    for directory in directories:
        name=directory.relative_to(ROOT).as_posix()
        proc=subprocess.run([sys.executable,"-B","-c",RUNNER],cwd=directory,
                            capture_output=True,text=True)
        print(f"== {name} ==\n{proc.stderr}",end="",flush=True)
        lines=[s[len(REPORT_PREFIX):] for s in proc.stdout.splitlines()
               if s.startswith(REPORT_PREFIX)]
        if len(lines)!=1:
            reports.append({"pilot":name,"status":"missing_test_summary","exit":proc.returncode})
            passed=False
            continue
        r=json.loads(lines[0])
        reports.append({"pilot":name,**r})
        if (proc.returncode or r["tests"] < REQUIRED_MINIMUM.get(name,1)
                or not r["successful"] or (args.require_no_skips and r["skipped"])):
            passed=False
    print(json.dumps({"pilots":reports,"matched":passed,"require_no_skips":args.require_no_skips},indent=2))
    return int(not passed)


if __name__=="__main__":
    raise SystemExit(main())
