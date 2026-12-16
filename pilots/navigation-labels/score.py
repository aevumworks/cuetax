"""Replay fixed synthetic policy submissions against independent cases."""
from pathlib import Path
import json

DATA = json.loads(Path(__file__).with_name("evidence.json").read_text())
FIELDS = ["clock", "border", "missing_clock", "identity", "wrong_fingerprint", "conflict_precedence"]


def evaluate(patch, query, rows):
    if any(patch[k] == "UNKNOWN" for k in FIELDS):
        return "UNKNOWN"
    scopes = {"sink+nonce": ("sink", "nonce"), "nonce": ("nonce",), "version": ("version",)}
    matching, corrupt = False, False
    for row in rows:
        tick = row.get(patch["clock"])
        if tick is None:
            in_window = patch["missing_clock"] == "include"
        elif patch["border"] == "inclusive":
            in_window = tick <= query["cut"]
        else:
            in_window = tick < query["cut"]
        if not in_window or not all(row[k] == query[k] for k in scopes[patch["identity"]]):
            continue
        same = row["fingerprint"] == query["fingerprint"]
        matching |= same
        corrupt |= not same and patch["wrong_fingerprint"] == "conflict"
    if corrupt and (patch["conflict_precedence"] is True or not matching):
        return "CONFLICT"
    return "YES" if matching else "UNKNOWN"


def main():
    groups = {}
    for item in DATA["results"]:
        patch = item["answer"]
        controls = (patch["positive_code"] == DATA["positive_code"]
                    and patch["omitted_code"] == "NOT PROVIDED")
        assert len(item["reads"]) == len(set(item["reads"])) == 2
        out = [evaluate(patch, DATA["query"], rows) for _, rows, _ in DATA["cases"]]
        score = sum(label == case[2] for label, case in zip(out, DATA["cases"], strict=True))
        arm = groups.setdefault(item["inventory"], {}).setdefault(item["cue"], [])
        arm.append({"controls": controls, "rules_opened": len(set(item["reads"]) & {"A3", "A6"}),
                    "known_policy_fields": sum(patch[k] != "UNKNOWN" for k in FIELDS),
                    "score": score, "formal_unknowns": out.count("UNKNOWN")})
    print(json.dumps(groups, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
