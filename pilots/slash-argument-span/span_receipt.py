"""Validate an independently approved UTF-8 input span against delivered arguments."""
import argparse
import hashlib
import json
from pathlib import Path

LIMIT = 4 * 1024 * 1024


def bounded(path):
    with path.open("rb") as f:
        raw = f.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("file budget exceeded")
    raw.decode("utf-8", "strict")
    return raw


def check(source, actual, source_pin, start, end):
    if len(source) > LIMIT or len(actual) > LIMIT:
        raise ValueError("file budget exceeded")
    if hashlib.sha256(source).hexdigest() != source_pin:
        raise ValueError("source pin mismatch")
    if not (type(start) is type(end) is int and 0 <= start <= end <= len(source)):
        raise ValueError("invalid span")
    # Validate the full input and each span boundary, including an empty span.
    for part in (source, source[:start], source[:end], actual):
        part.decode("utf-8", "strict")
    expected = source[start:end]
    matched = expected == actual
    mismatch = next((i for i, (a,b) in enumerate(zip(expected,actual)) if a!=b),
                    min(len(expected),len(actual)))
    return {"accepted":matched,"expected_bytes":len(expected),"delivered_bytes":len(actual),
            "first_difference_byte":None if matched else mismatch,
            "expected_sha256":hashlib.sha256(expected).hexdigest(),
            "delivered_sha256":hashlib.sha256(actual).hexdigest()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("delivered",type=Path)
    p.add_argument("--source-sha256",required=True)
    p.add_argument("--start",required=True,type=int)
    p.add_argument("--end",required=True,type=int)
    a=p.parse_args()
    try:
        r=check(bounded(a.source),bounded(a.delivered),a.source_sha256,a.start,a.end)
        print(json.dumps(r,sort_keys=True))
        return 0 if r["accepted"] else 1
    except (ValueError,OSError):
        p.exit(2,"invalid, unreadable, or unapproved span input\n")


if __name__=="__main__":
    raise SystemExit(main())
