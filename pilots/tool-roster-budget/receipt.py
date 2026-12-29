"""Bounded declared tool admission and exact selected function name receipt."""
import argparse
import hashlib
import json
from pathlib import Path
import re

MAX_BYTES = 2 * 1024 * 1024
MAX_NAMES = 4096
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}\Z")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def decode(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("JSON byte budget")
    def invalid(_):
        raise ValueError("nonfinite")
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique, parse_constant=invalid)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def valid_name(value):
    return isinstance(value, str) and NAME.fullmatch(value) is not None


def plan(contract_raw, pin):
    if not isinstance(pin, str) or sha(contract_raw) != pin:
        raise ValueError("approved contract pin mismatch")
    value = decode(contract_raw)
    if (not isinstance(value, dict) or set(value) != {"max_declarations", "groups"}
            or type(value["max_declarations"]) is not int or not 1 <= value["max_declarations"] <= MAX_NAMES
            or not isinstance(value["groups"], list) or len(value["groups"]) > MAX_NAMES):
        raise ValueError("bounded group contract required")
    groups, cap = value["groups"], value["max_declarations"]
    seen, admitted, required = set(), set(), set()
    for i, group in enumerate(groups):
        if (not isinstance(group, dict) or set(group) != {"required", "names"}
                or type(group["required"]) is not bool or not isinstance(group["names"], list)
                or not 1 <= len(group["names"]) <= MAX_NAMES
                or any(not valid_name(v) for v in group["names"])):
            raise ValueError("invalid atomic group")
        names = set(group["names"])
        if len(names) != len(group["names"]) or seen & names:
            raise ValueError("ambiguous catalog identity")
        seen |= names
        if len(seen) > MAX_NAMES:
            raise ValueError("catalog budget")
        if group["required"]:
            required |= names
            admitted.add(i)
    count = len(required)
    if count > cap:
        raise ValueError("mandatory set exceeds declared limit")
    # First-fit in caller-provided priority order, all-or-none per group;
    # preserve original group order in the final plan. No semantic ranking.
    for i, group in enumerate(groups):
        if not group["required"] and count + len(group["names"]) <= cap:
            admitted.add(i)
            count += len(group["names"])
    chosen = [name for i, g in enumerate(groups) if i in admitted for name in g["names"]]
    return {"max_declarations": cap, "required": sorted(required), "selected": chosen,
            "admitted_groups": sorted(admitted), "omitted_groups": sorted(set(range(len(groups)))-admitted)}


def review(contract_raw, observed_raw, pin):
    selected = plan(contract_raw, pin)
    body = decode(observed_raw)
    if not isinstance(body, dict) or not isinstance(body.get("tools"), list) or len(body["tools"]) > MAX_NAMES:
        raise ValueError("explicit wire tool array required")
    names = []
    for wrapper in body["tools"]:
        if (not isinstance(wrapper, dict) or set(wrapper) != {"functionDeclarations"}
                or not isinstance(wrapper["functionDeclarations"], list)):
            raise ValueError("only ordinary function declaration wrappers supported")
        for item in wrapper["functionDeclarations"]:
            if not isinstance(item, dict) or not valid_name(item.get("name")):
                raise ValueError("invalid declaration identity")
            names.append(item["name"])
            if len(names) > MAX_NAMES:
                raise ValueError("observed declaration budget")
    expected = selected["selected"]
    observed = set(names)
    want = set(expected)
    missing_required = len(set(selected["required"]) - observed)
    violations = set()
    if len(names) > selected["max_declarations"]:
        violations.add("declaration_budget_exceeded")
    if len(observed) != len(names):
        violations.add("duplicate_declaration_names")
    if missing_required:
        violations.add("required_names_missing")
    if names != expected:
        violations.add("selected_roster_changed")
    return {"matched": not violations, "contract_sha256": pin,
            "wrapper_count": len(body["tools"]), "declaration_count": len(names),
            "distinct_count": len(observed), "max_declarations": selected["max_declarations"],
            "planned_count": len(expected), "required_missing": missing_required,
            "missing_names": len(want-observed), "extra_names": len(observed-want),
            "violations": sorted(violations), "dispatch_authorized": False}


def read(path):
    with path.open("rb") as stream:
        return stream.read(MAX_BYTES + 1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("contract", type=Path)
    p.add_argument("observed", type=Path, nargs="?")
    p.add_argument("--require-contract-sha256", required=True)
    a = p.parse_args()
    try:
        approved = read(a.contract)
        result = plan(approved, a.require_contract_sha256) if a.observed is None else review(
            approved, read(a.observed), a.require_contract_sha256)
    except (OSError, ValueError, TypeError, RecursionError):
        p.exit(2, "tool roster evidence unavailable\n")
    print(json.dumps(result, sort_keys=True))
    return int(a.observed is not None and not result["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
