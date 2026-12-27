"""Pinned append-only context witnesses for more than one continuation."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from compact_receipt import HEX, compare_digests, turn_digest
from context_receipt import MAX_BYTES, MAX_TURNS, decode, extract, read, turns

SCHEMA = "cuetax-context-chain-sha256-v1"
STEP = re.compile(r"[A-Za-z0-9_-]{1,48}\Z")
MAX_STEPS = 64


def validate_steps(value, compact):
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_STEPS:
        raise ValueError("step budget")
    key = "append_sha256" if compact else "append"
    seen = set()
    total = 0
    for row in value:
        if not isinstance(row, dict) or set(row) != {"id", key}:
            raise ValueError("invalid step")
        label = row["id"]
        if not isinstance(label, str) or not STEP.fullmatch(label) or label in seen:
            raise ValueError("invalid or duplicate step identity")
        seen.add(label)
        if compact:
            values = row[key]
            if not isinstance(values, list) or not values or any(
                    not isinstance(h, str) or not HEX.fullmatch(h) for h in values):
                raise ValueError("invalid digest list")
        else:
            values = turns(row[key])
        total += len(values)
        if total > MAX_TURNS:
            raise ValueError("cumulative turn budget")
    return value


def capture(raw, pin):
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("approval pin mismatch")
    approved = decode(raw)
    if not isinstance(approved, dict) or set(approved) != {"steps"}:
        raise ValueError("approved steps required")
    steps = validate_steps(approved["steps"], False)
    return {"schema": SCHEMA, "approved_sha256": pin,
            "steps": [{"id": row["id"], "append_sha256": [turn_digest(t) for t in row["append"]]}
                      for row in steps]}


def verify(manifest, observations):
    if (not isinstance(manifest, dict) or set(manifest) != {"schema", "approved_sha256", "steps"}
            or manifest["schema"] != SCHEMA or not isinstance(manifest["approved_sha256"], str)
            or not HEX.fullmatch(manifest["approved_sha256"])):
        raise ValueError("invalid chain manifest")
    steps = validate_steps(manifest["steps"], True)
    if not isinstance(observations, dict) or set(observations) != {"requests"}:
        raise ValueError("request observations required")
    requests = observations["requests"]
    if not isinstance(requests, dict) or requests.keys() - {s["id"] for s in steps}:
        raise ValueError("unknown request identities")
    expected = []
    rows = []
    grouped = {"matches": [], "differs": [], "unverified": []}
    for step in steps:
        label = step["id"]
        expected.extend(step["append_sha256"])
        if label not in requests or requests[label] is None:
            result = {"expected_turns": len(expected), "observed_turns": None,
                      "first_differing_turn": None, "status": "unverified"}
        else:
            try:
                result = compare_digests(expected, extract(requests[label]))
                result["status"] = "matches" if result.pop("matched") else "differs"
            except (ValueError, UnicodeError, RecursionError):
                result = {"expected_turns": len(expected), "observed_turns": None,
                          "first_differing_turn": None, "status": "unverified"}
        grouped[result["status"]].append(label)
        rows.append({"id": label, **result})
    status = "unverified" if grouped["unverified"] else "differs" if grouped["differs"] else "matches"
    return {"status": status, "matched": status == "matches",
            "first_nonmatching_step": next((r["id"] for r in rows if r["status"] != "matches"), None),
            "step_ids_by_status": grouped, "steps": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("capture")
    c.add_argument("approved", type=Path)
    c.add_argument("--require-approved-sha256", required=True)
    c.add_argument("--out", type=Path, required=True)
    v = sub.add_parser("verify")
    v.add_argument("manifest", type=Path)
    v.add_argument("observations", type=Path)
    v.add_argument("--require-contract-sha256", required=True)
    args = p.parse_args()
    try:
        if args.mode == "capture":
            manifest = capture(read(args.approved), args.require_approved_sha256)
            data = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode("utf8")
            if len(data) > MAX_BYTES:
                raise ValueError("manifest byte budget")
            with args.out.open("xb") as stream:
                stream.write(data)
            print(json.dumps({"contract_sha256": hashlib.sha256(data).hexdigest(),
                              "step_count": len(manifest["steps"])}))
            return 0
        raw = read(args.manifest)
        pin = hashlib.sha256(raw).hexdigest()
        if pin != args.require_contract_sha256:
            raise ValueError("manifest pin mismatch")
        report = verify(decode(raw), decode(read(args.observations)))
        report["contract_sha256"] = pin
    except (OSError, ValueError, UnicodeError, RecursionError):
        p.exit(2, "context chain receipt unavailable\n")
    print(json.dumps(report, sort_keys=True))
    return {"matches": 0, "differs": 1, "unverified": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
