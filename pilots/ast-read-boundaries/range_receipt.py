"""Check declared source-range delivery evidence; no memory or file possession claim."""
import argparse
import json
import re
import sys

MAX_BYTES = 2 * 1024 * 1024
MAX_RECEIPTS = 4096
MAX_LINE = 1_000_000
KEYS = ("reader", "epoch", "path", "source_sha256")


def strict_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate member")
        obj[key] = value
    return obj


def validate(row):
    if not isinstance(row, dict) or set(row) != set(KEYS) | {"start_line", "end_line"}:
        raise ValueError("invalid receipt fields")
    if any(not isinstance(row[k], str) or not row[k].strip()
           or len(row[k]) > 4096 for k in KEYS):
        raise ValueError("invalid identity component")
    if not re.fullmatch("[0-9a-f]{64}", row["source_sha256"]):
        raise ValueError("invalid source version")
    a,b = row["start_line"],row["end_line"]
    if type(a) is not int or type(b) is not int or not 1 <= a <= b <= MAX_LINE:
        raise ValueError("invalid physical line range")
    return tuple(row[k] for k in KEYS), a, b


def missing_ranges(first, last, intervals):
    cursor=first
    missing=[]
    for a,b in sorted(intervals):
        if b<cursor or a>last:
            continue
        if a>cursor:
            missing.append([cursor,min(a-1,last)])
        cursor=max(cursor,b+1)
        if cursor>last:
            break
    if cursor<=last:
        missing.append([cursor,last])
    return missing


def audit(data):
    if not isinstance(data,dict) or set(data)!={"request","delivered"}:
        raise ValueError("expected request and delivered records")
    key,first,last=validate(data["request"])
    rows=data["delivered"]
    if not isinstance(rows,list) or len(rows)>MAX_RECEIPTS:
        raise ValueError("receipt count exceeds budget")
    matching=[]
    for row in rows:
        received,a,b=validate(row)
        if received==key:
            matching.append((a,b))
    gaps=missing_ranges(first,last,matching)
    return {"covered_by_declared_receipts":not gaps,
            "missing_ranges":gaps,"matching_receipts":len(matching)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",help="local JSON file, or - for stdin")
    a=p.parse_args()
    try:
        if a.input=="-":
            raw=sys.stdin.buffer.read(MAX_BYTES+1)
        else:
            with open(a.input,"rb") as f:
                raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise ValueError("input byte budget exceeded")
        report=audit(json.loads(raw.decode("utf-8"),object_pairs_hook=strict_object))
    except (OSError,UnicodeError,ValueError,TypeError,RecursionError):
        p.error("invalid range receipt input")
    print(json.dumps(report))
    return int(not report["covered_by_declared_receipts"])


if __name__=="__main__":
    raise SystemExit(main())
