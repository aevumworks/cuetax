"""Offline receipt for independently approved Gemini context and continuation."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

MAX_BYTES = 512 * 1024
MAX_TURNS = 512


@dataclass(frozen=True)
class Number:
    # Preserve numeric spelling and distinguish it from a JSON string.
    lexical: str


def number(raw):
    if len(raw) > 160:
        raise ValueError("number budget")
    return Number(raw)


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate JSON member")
        result[k] = v
    return result


def reject_constant(_):
    raise ValueError("nonfinite number")


def decode(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("JSON byte budget")
    parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                        parse_int=number, parse_float=number, parse_constant=reject_constant)
    stack = [(parsed, 0)]
    count = 0
    while stack:
        value, depth = stack.pop()
        count += 1
        if count > 20000 or depth > 24:
            raise ValueError("JSON tree budget")
        if isinstance(value, dict):
            for k, v in value.items():
                k.encode("utf-8")
                stack.append((v, depth + 1))
        elif isinstance(value, list):
            stack.extend((v, depth + 1) for v in value)
        elif isinstance(value, str):
            value.encode("utf-8")
    return parsed


def read(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("file budget")
    return raw


def turns(value):
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_TURNS:
        raise ValueError("expected bounded nonempty contents")
    for row in value:
        if not isinstance(row, dict) or row.get("role") not in ("user", "model"):
            raise ValueError("explicit user/model role required")
        parts = row.get("parts")
        if not isinstance(parts, list) or not parts or any(not isinstance(p, dict) for p in parts):
            raise ValueError("nonempty parts object list required")
    return value


def extract(body):
    if not isinstance(body, dict) or "contents" not in body:
        raise ValueError("request contents unavailable")
    return turns(body["contents"])


def compare(expected, received):
    expected = turns(expected)
    received = turns(received)
    shared = min(len(expected), len(received))
    differences = [i for i in range(shared) if expected[i] != received[i]]
    if len(expected) != len(received):
        differences.append(shared)
    return {"matched": not differences, "expected_turns": len(expected),
            "observed_turns": len(received),
            "first_differing_turn": min(differences) if differences else None}


def review(contract, first_request, continuation_request):
    if not isinstance(contract, dict) or set(contract) != {"contents", "append"}:
        raise ValueError("independent contents/append contract required")
    base, appended = turns(contract["contents"]), turns(contract["append"])
    if len(base) + len(appended) > MAX_TURNS:
        raise ValueError("continuation turn budget")
    first = compare(base, extract(first_request))
    continuation = compare(base + appended, extract(continuation_request))
    return {"matched": first["matched"] and continuation["matched"],
            "first": first, "continuation": continuation}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved", type=Path)
    p.add_argument("first_request", type=Path)
    p.add_argument("continuation_request", type=Path)
    p.add_argument("--require-contract-sha256", required=True)
    args = p.parse_args()
    try:
        raw = read(args.approved)
        pin = hashlib.sha256(raw).hexdigest()
        if pin != args.require_contract_sha256:
            raise ValueError("approved contract pin mismatch")
        report = review(decode(raw), decode(read(args.first_request)),
                        decode(read(args.continuation_request)))
        report["contract_sha256"] = pin
    except (OSError, ValueError, UnicodeError, RecursionError):
        p.exit(2, "context receipt unavailable\n")
    print(json.dumps(report, sort_keys=True))
    return int(not report["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
