"""Offline receipt of an independently declared workflow job/step matrix."""
import argparse
import json
from pathlib import Path
import re


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key]=value
    return result


def load(path):
    with Path(path).open("rb") as f:
        raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:
        raise ValueError("receipt too large")
    return json.loads(raw,object_pairs_hook=unique)


def distinct(rows):
    result={}
    if not isinstance(rows,list):
        raise ValueError("expected sequence")
    for row in rows:
        name=row["name"]
        if not isinstance(name,str) or not name or name in result:
            raise ValueError("empty or ambiguous name")
        result[name]=row
    return result


def success(row):
    return row.get("status")=="completed" and row.get("conclusion")=="success"


def review(plan,observation):
    run=observation["run"]
    if (not re.fullmatch(r"[0-9a-f]{40}",plan["commit"]) or
        plan["repo"]!=observation["repo"] or plan["commit"]!=observation["queried_commit"]
        or plan["run_id"]!=run["id"] or plan["workflow"]!=run["name"]):
        raise ValueError("observation does not name the approved run/commit/workflow")
    expected=plan["required_jobs"]
    if not isinstance(expected,dict) or not expected:
        raise ValueError("empty job matrix")
    jobs=distinct(observation["jobs"])
    if any(j["run_id"]!=run["id"] for j in jobs.values()):
        raise ValueError("mixed run IDs")
    ids=[j["id"] for j in jobs.values()]
    if len(set(ids))!=len(ids):
        raise ValueError("duplicate job ID")
    rows=[]
    for name,required in sorted(expected.items()):
        if not isinstance(required,list) or not required or len(set(required))!=len(required):
            raise ValueError("empty or duplicate required steps")
        job=jobs.get(name)
        if job is None:
            rows.append({"name":name,"state":"missing","missing_steps":required,"nonpassing_steps":[]})
            continue
        steps=distinct(job.get("steps",[]))
        absent=sorted(set(required)-steps.keys())
        nonpassing=[{"name":s,"status":steps[s].get("status"),"conclusion":steps[s].get("conclusion")}
                    for s in required if s in steps and not success(steps[s])]
        rows.append({"name":name,"state":"pass" if success(job) and not absent and not nonpassing else "unverified",
                     "status":job.get("status"),"conclusion":job.get("conclusion"),
                     "missing_steps":absent,"nonpassing_steps":nonpassing})
    unexpected=sorted(jobs.keys()-expected.keys())
    return {"scope":"declared_job_and_step_status_only","run_conclusion":run.get("conclusion"),
            "matches":success(run) and not unexpected and all(row["state"]=="pass" for row in rows),
            "passed_jobs":sum(row["state"]=="pass" for row in rows),"required_jobs":len(expected),
            "unexpected_jobs":unexpected,"jobs":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot",type=Path)
    p.add_argument("--case",type=int)
    a=p.parse_args()
    try:
        data=load(a.snapshot)
        if a.case is not None:
            if a.case<0:raise ValueError("invalid case")
            data=data[a.case]
        result=review(data["plan"],data["observation"])
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError) as exc:
        p.exit(2,f"review unavailable: {exc}\n")
    print(json.dumps(result,indent=2))
    return 0 if result["matches"] else 1


if __name__=="__main__":
    raise SystemExit(main())
