"""Check proposed memory edit targets against independently captured section visibility."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

MAX_BYTES = 2 * 1024 * 1024
SCHEMA = "cuetax.memory-visibility.v1"


def unique(pairs):
    d = {}
    for key, value in pairs:
        if key in d:
            raise ValueError("duplicate JSON field")
        d[key] = value
    return d


def constant(_):
    raise ValueError("nonfinite constant")


def read(path, pin=None):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("bounded capture required")
    digest = hashlib.sha256(raw).hexdigest()
    if pin is not None and digest != pin:
        raise ValueError("independent capture pin differs")
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique, parse_constant=constant), digest


def heading(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or value.startswith("#") or "\n" in value or "\r" in value
            or len(value.encode("utf8")) > 1024):
        raise ValueError("canonical exact heading required")
    return value


def checkpoint(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value):
        raise ValueError("checkpoint identity required")
    return value


def sections(data, kind):
    if (not isinstance(data, dict) or set(data) != {"schema", "checkpoint_id", "kind", "complete", "sections"}
            or data["schema"] != SCHEMA or data["kind"] != kind or data["complete"] is not True):
        raise ValueError("complete declared structured capture required")
    owner = checkpoint(data["checkpoint_id"])
    rows = data["sections"]
    if not isinstance(rows, list) or len(rows) > 256:
        raise ValueError("section roster budget")
    seen = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"heading", "lines"}:
            raise ValueError("section shape")
        key = heading(row["heading"])
        lines = row["lines"]
        if not isinstance(lines, list) or not lines or len(lines) > 50_000:
            raise ValueError("line roster budget")
        if any(not isinstance(line, str) or "\n" in line or len(line.encode("utf8")) > 200_000
               for line in lines):
            raise ValueError("invalid exact section lines")
        seen.setdefault(key, []).append(tuple(lines))
    return owner, seen


def review(prior, visible, edits):
    a_owner, a = sections(prior, "prior")
    b_owner, b = sections(visible, "visible")
    if (not isinstance(edits, dict) or set(edits) != {"schema", "checkpoint_id", "edits"}
            or edits["schema"] != SCHEMA or a_owner != b_owner or checkpoint(edits["checkpoint_id"]) != a_owner):
        raise ValueError("checkpoint association differs")
    if not b.keys() <= a.keys():
        raise ValueError("visible capture contains unknown section")
    requests = edits["edits"]
    if not isinstance(requests, list) or len(requests) > 256:
        raise ValueError("edit roster budget")
    result = []
    touched = set()
    for i, edit in enumerate(requests):
        if (not isinstance(edit, dict) or set(edit) != {"op", "heading", "content"}
                or edit["op"] not in ("add", "replace", "delete")
                or not isinstance(edit["content"], str)
                or len(edit["content"].encode("utf8")) > 200_000):
            raise ValueError("edit shape")
        key = heading(edit["heading"])
        if key in touched:
            raise ValueError("duplicate edit target")
        touched.add(key)
        prior_matches, shown = a.get(key, []), b.get(key, [])
        if edit["op"] == "add":
            reason = "unused_heading" if not prior_matches else "existing_heading"
        elif not prior_matches:
            reason = "missing_prior"
        elif len(prior_matches) != 1 or len(shown) > 1:
            reason = "ambiguous_heading"
        elif not shown:
            reason = "not_visible"
        elif prior_matches[0] != shown[0]:
            reason = "not_exactly_visible"
        else:
            reason = "complete_unique_visibility"
        result.append({"edit_ordinal": i, "observed_condition": reason,
                       "qualified": reason in ("unused_heading", "complete_unique_visibility")})
    return {"matches": all(r["qualified"] for r in result), "checked_edits": len(result),
            "refused_edits": sum(not r["qualified"] for r in result), "edits": result}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("prior")
    p.add_argument("visible")
    p.add_argument("edits")
    p.add_argument("--require-prior-sha256", required=True)
    p.add_argument("--require-visible-sha256", required=True)
    a = p.parse_args()
    try:
        prior, psha = read(a.prior, a.require_prior_sha256)
        visible, vsha = read(a.visible, a.require_visible_sha256)
        edits, esha = read(a.edits)
        r = review(prior, visible, edits)
        r.update(prior_sha256=psha, visible_sha256=vsha, edits_sha256=esha)
    except (ValueError, OSError, TypeError, RecursionError):
        print("unavailable: invalid or unapproved section observation", file=sys.stderr)
        return 2
    print(json.dumps(r, sort_keys=True))
    return 0 if r["matches"] else 1


if __name__ == "__main__":
    sys.exit(main())
