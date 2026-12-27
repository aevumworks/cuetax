"""Offline receipt of an independently declared workflow job/step matrix."""
import argparse
from datetime import datetime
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


def utc(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",value):
        return None
    try:return datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ")
    except ValueError:return None


def timing(job,start):
    began,ended=utc(job.get("started_at")),utc(job.get("completed_at"))
    if began is None or ended is None or ended<began:
        return "unknown"
    if ended<start:return "completed_before_attempt"
    if began>=start:return "started_within_attempt"
    return "unknown"


def review(plan,observation):
    run=observation["run"]
    if (not re.fullmatch(r"[0-9a-f]{40}",plan["commit"]) or
        plan["repo"]!=observation["repo"] or plan["commit"]!=observation["queried_commit"]
        or plan["run_id"]!=run["id"] or plan["workflow"]!=run["name"]):
        raise ValueError("observation does not name the approved run/commit/workflow")
    attempt=plan.get("attempt")
    fresh=plan.get("require_fresh",False)
    if type(fresh) is not bool or ("attempt" in plan and (type(attempt) is not int or attempt<1)) or (fresh and attempt is None):
        raise ValueError("invalid attempt selection")
    start=None
    if attempt is not None:
        start=utc(run.get("run_started_at"))
        if (type(run.get("run_attempt")) is not int or run["run_attempt"]!=attempt
                or run.get("head_sha")!=plan["commit"] or start is None):
            raise ValueError("observation does not name the approved attempt")
    expected=plan["required_jobs"]
    if not isinstance(expected,dict) or not expected:
        raise ValueError("empty job matrix")
    jobs=distinct(observation["jobs"])
    if any(j["run_id"]!=run["id"] for j in jobs.values()):
        raise ValueError("mixed run IDs")
    if attempt is not None and any(type(j.get("run_attempt")) is not int or j["run_attempt"]!=attempt
                                   or j.get("head_sha")!=plan["commit"] for j in jobs.values()):
        raise ValueError("mixed or unknown job attempt metadata")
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
    result={"scope":"declared_job_and_step_status_only","run_conclusion":run.get("conclusion"),
            "matches":success(run) and not unexpected and all(row["state"]=="pass" for row in rows),
            "passed_jobs":sum(row["state"]=="pass" for row in rows),"required_jobs":len(expected),
            "unexpected_jobs":unexpected,"jobs":rows}
    if attempt is not None:
        for row in rows:
            row["timing_evidence"]=timing(jobs[row["name"]],start) if row["name"] in jobs else "unknown"
        passing=[r for r in rows if r["state"]=="pass"]
        within=sum(r["timing_evidence"]=="started_within_attempt" for r in passing)
        carried=sum(r["timing_evidence"]=="completed_before_attempt" for r in passing)
        unknown=len(passing)-within-carried
        result.update(scope="declared_attempt_effective_job_and_step_status",attempt=attempt,
                      require_fresh=fresh,effective_matches=result["matches"],
                      within_attempt_passed_jobs=within,carried_passed_jobs=carried,unknown_timing_passed_jobs=unknown)
        if fresh:
            if unknown:raise ValueError("passing job timing unavailable for strict attempt review")
            result["matches"]=result["effective_matches"] and within==len(expected)
    return result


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
