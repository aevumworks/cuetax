"""Capture a pinned context manifest and compare without the original approval."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from context_receipt import MAX_BYTES, MAX_TURNS, Number, decode, extract, read, turns

SCHEMA = "cuetax-context-turn-sha256-v1"
HEX = re.compile(r"[0-9a-f]{64}\Z")


def tagged(value):
    if isinstance(value, Number):
        return ["number", value.lexical]
    if value is None:
        return ["null"]
    if type(value) is bool:
        return ["boolean", value]
    if isinstance(value, str):
        return ["string", value]
    if isinstance(value, list):
        return ["array", [tagged(item) for item in value]]
    if isinstance(value, dict):
        return ["object", [[key, tagged(value[key])] for key in sorted(value)]]
    raise ValueError("unparsed JSON value")


def turn_digest(turn):
    encoded = json.dumps(tagged(turn), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(SCHEMA.encode("ascii") + b"\0" + encoded).hexdigest()


def capture(approved_raw, required_pin):
    pin = hashlib.sha256(approved_raw).hexdigest()
    if pin != required_pin:
        raise ValueError("approved contract pin mismatch")
    contract = decode(approved_raw)
    if not isinstance(contract, dict) or set(contract) != {"contents", "append"}:
        raise ValueError("independent contents/append contract required")
    base, appended = turns(contract["contents"]), turns(contract["append"])
    if len(base) + len(appended) > MAX_TURNS:
        raise ValueError("continuation turn budget")
    return {"schema": SCHEMA, "approved_sha256": pin,
            "contents_sha256": [turn_digest(t) for t in base],
            "append_sha256": [turn_digest(t) for t in appended]}


def validate(manifest):
    if (not isinstance(manifest, dict) or
            set(manifest) != {"schema", "approved_sha256", "contents_sha256", "append_sha256"} or
            manifest["schema"] != SCHEMA):
        raise ValueError("unknown manifest")
    if not isinstance(manifest["approved_sha256"], str) or not HEX.fullmatch(manifest["approved_sha256"]):
        raise ValueError("approved digest missing")
    result = []
    for name in ("contents_sha256", "append_sha256"):
        digests = manifest[name]
        if not isinstance(digests, list) or not 1 <= len(digests) <= MAX_TURNS:
            raise ValueError("manifest turn budget")
        if any(not isinstance(h, str) or not HEX.fullmatch(h) for h in digests):
            raise ValueError("invalid turn digest")
        result.append(digests)
    if sum(map(len, result)) > MAX_TURNS:
        raise ValueError("continuation turn budget")
    return result


def compare_digests(expected, received):
    observed = [turn_digest(t) for t in turns(received)]
    shared = min(len(expected), len(observed))
    differences = [i for i in range(shared) if expected[i] != observed[i]]
    if len(expected) != len(observed):
        differences.append(shared)
    return {"matched": not differences, "expected_turns": len(expected),
            "observed_turns": len(observed),
            "first_differing_turn": min(differences) if differences else None}


def verify(manifest, first_request, continuation_request):
    base, append = validate(manifest)
    first = compare_digests(base, extract(first_request))
    continuation = compare_digests(base + append, extract(continuation_request))
    return {"matched": first["matched"] and continuation["matched"],
            "first": first, "continuation": continuation}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("capture")
    c.add_argument("approved", type=Path)
    c.add_argument("--require-approved-sha256", required=True)
    c.add_argument("--out", type=Path, required=True)
    v = sub.add_parser("verify")
    v.add_argument("manifest", type=Path)
    v.add_argument("first_request", type=Path)
    v.add_argument("continuation_request", type=Path)
    v.add_argument("--require-contract-sha256", required=True)
    args = p.parse_args()
    try:
        if args.mode == "capture":
            manifest = capture(read(args.approved), args.require_approved_sha256)
            encoded = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode("utf8")
            if len(encoded) > MAX_BYTES:
                raise ValueError("manifest budget")
            with args.out.open("xb") as out:
                out.write(encoded)
            print(json.dumps({"contract_sha256": hashlib.sha256(encoded).hexdigest(),
                              "approved_sha256": manifest["approved_sha256"],
                              "contents_turns": len(manifest["contents_sha256"]),
                              "append_turns": len(manifest["append_sha256"])}))
            return 0
        raw = read(args.manifest)
        pin = hashlib.sha256(raw).hexdigest()
        if pin != args.require_contract_sha256:
            raise ValueError("manifest pin mismatch")
        report = verify(decode(raw), decode(read(args.first_request)),
                        decode(read(args.continuation_request)))
        report["contract_sha256"] = pin
    except (OSError, ValueError, UnicodeError, RecursionError):
        p.exit(2, "compact context receipt unavailable\n")
    print(json.dumps(report, sort_keys=True))
    return int(not report["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
