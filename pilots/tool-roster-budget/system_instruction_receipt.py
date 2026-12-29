"""Check a pinned text-only Gemini system instruction on every captured request."""
import argparse
import json
from pathlib import Path
from decimal import InvalidOperation

from receipt import read, sha
from declaration_receipt import decode, same

MAX_REQUESTS=4096


def text_instruction(value):
    return (isinstance(value,dict) and set(value)=={"role","parts"}
            and value["role"]=="user" and isinstance(value["parts"],list)
            and 1<=len(value["parts"])<=MAX_REQUESTS
            and all(isinstance(part,dict) and set(part)=={"text"}
                    and isinstance(part["text"],str) for part in value["parts"]))


def review(approved_raw, observed_raw, pin):
    if not isinstance(pin,str) or sha(approved_raw)!=pin:
        raise ValueError("independent approval pin mismatch")
    approved=decode(approved_raw);actual=decode(observed_raw)
    if (not isinstance(approved,dict) or set(approved)!={"request_count","systemInstruction"}
            or type(approved["request_count"]) is not int
            or not 1<=approved["request_count"]<=MAX_REQUESTS
            or not text_instruction(approved["systemInstruction"])):
        raise ValueError("bounded text-only approval required")
    if (not isinstance(actual,dict) or set(actual)!={"requests"}
            or not isinstance(actual["requests"],list)
            or len(actual["requests"])>MAX_REQUESTS
            or any(not isinstance(row,dict) for row in actual["requests"])):
        raise ValueError("captured request sequence required")
    requests=actual["requests"]
    changed=[];missing=[];unsupported=[]
    for i,row in enumerate(requests):
        if "systemInstruction" not in row:missing.append(i)
        elif not text_instruction(row["systemInstruction"]):unsupported.append(i)
        elif not same(row["systemInstruction"],approved["systemInstruction"]):changed.append(i)
    complete=len(requests)==approved["request_count"] and not missing and not unsupported
    return {"matched":complete and not changed,"available":complete,
            "expected_requests":approved["request_count"],"observed_requests":len(requests),
            "changed_indices":changed,"missing_indices":missing,"unsupported_indices":unsupported,
            "contract_sha256":pin,"dispatch_authorized":False,
            "scope":"ordered text-only system instruction identity; not semantics, enforcement or dispatch"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-contract-sha256",required=True)
    a=p.parse_args()
    try:r=review(read(a.approved),read(a.observed),a.require_contract_sha256)
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError,InvalidOperation):
        p.exit(2,"system instruction identity unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return 2 if not r["available"] else int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
