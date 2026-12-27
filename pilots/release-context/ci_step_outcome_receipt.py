"""Compare effective CI step statuses and selected pre-tolerance outcome evidence."""
import argparse
import json
from pathlib import Path
from ci_matrix_receipt import distinct, load, review as matrix_review


VALUES = {"success", "failure", "cancelled", "skipped"}


def review(plan, observation):
    effective = matrix_review(plan, observation)
    attempt = plan.get("attempt")
    if type(attempt) is not int or attempt < 1:
        raise ValueError("raw outcome review requires a pinned run attempt")
    required = plan["required_step_outcomes"]
    if not isinstance(required, dict) or not required:
        raise ValueError("explicit raw outcome requirements needed")
    expected = set()
    for job, steps in required.items():
        if (job not in plan["required_jobs"] or not isinstance(steps, list) or not steps
                or len(set(steps)) != len(steps) or set(steps) - set(plan["required_jobs"][job])):
            raise ValueError("raw steps must be independently required in the matrix")
        expected.update((job, step) for step in steps)
    jobs = distinct(observation["jobs"])
    records = observation.get("step_outcomes", [])
    if not isinstance(records, list):
        raise ValueError("raw outcome records must be a sequence")
    seen = {}
    for item in records:
        key = item["job"], item["step"]
        job = jobs.get(key[0])
        if (key not in expected or key in seen or job is None or
                type(item.get("job_id")) is not int or item["job_id"] != job["id"] or
                type(item.get("run_id")) is not int or item["run_id"] != plan["run_id"] or
                type(item.get("attempt")) is not int or item["attempt"] != attempt or
                item.get("head_sha") != plan["commit"] or
                item.get("outcome") not in VALUES or item.get("conclusion") not in VALUES):
            raise ValueError("ambiguous or mismatched raw outcome identity")
        service_step = distinct(job.get("steps", [])).get(key[1])
        if service_step is None or service_step.get("conclusion") != item["conclusion"]:
            raise ValueError("raw outcome conclusion disagrees with service step")
        seen[key] = item
    rows = []
    for job, step in sorted(expected):
        item = seen.get((job, step))
        rows.append({"job": job, "step": step, "status": "missing" if item is None else
                     "pass" if item["outcome"] == "success" and item["conclusion"] == "success" else "nonpassing",
                     "outcome": None if item is None else item["outcome"],
                     "conclusion": None if item is None else item["conclusion"]})
    return {"scope": "selected_pinned_step_outcome_claims",
            "effective_matrix_matches": effective["matches"],
            "matches": effective["matches"] and all(r["status"] == "pass" for r in rows),
            "required_outcomes": len(rows), "passing_outcomes": sum(r["status"] == "pass" for r in rows),
            "outcomes": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot", type=Path)
    a = p.parse_args()
    try:
        data = load(a.snapshot)
        result = review(data["plan"], data["observation"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        p.exit(2, "raw step outcome review unavailable or ambiguous\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(not result["matches"])


if __name__ == "__main__":
    raise SystemExit(main())
