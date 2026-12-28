"""Hash only independently selected Gemini response-schema declarations."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
from tool_argument_gate import decode,read
from genai_ref_wire_receipt import legacy_projection,legacy_expected

HEX=re.compile(r"[a-f0-9]{64}\Z")
FORMAT="cuetax-genai-selected-response-schema-v1"
PATHS=("responseSchema","responseJsonSchema")


def sha(raw):return hashlib.sha256(raw).hexdigest()

def encode(doc):return json.dumps(doc,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")

def numeric(n):
    sign,digits,exp=Decimal(n).as_tuple()
    if not any(digits):return [0,"0",0]
    end=len(digits)
    while digits[end-1]==0:end-=1
    return [sign,"".join(map(str,digits[:end])),exp+len(digits)-end]

def tree(x):
    # Typed canonical value, with exact JSON numeric equality
    # rather than rounding/comparing a formatted float.
    if x is None:return ["null"]
    if type(x) is bool:return ["bool",x]
    if type(x) in (int,Decimal):return ["number",numeric(x)]
    if isinstance(x,str):return ["string",x]
    if isinstance(x,list):return ["array",[tree(v) for v in x]]
    if isinstance(x,dict):return ["object",[[k,tree(x[k])] for k in sorted(x)]]
    raise ValueError("unsupported JSON value")

def digest(x):return sha(encode(tree(x)))

def capture(approved,pin):
    normalized=legacy_expected(approved,pin)
    return {"format":FORMAT,"approved_sha256":pin,
            "paths":{"responseSchema":digest(normalized),"responseJsonSchema":digest(decode(approved))}}

def select(config):
    if not isinstance(config,dict):raise ValueError("generation config required")
    return {k:config[k] for k in ("responseMimeType",*PATHS) if k in config}

def observe(config):
    if not isinstance(config,dict) or set(config)-{"responseMimeType",*PATHS} or config.get("responseMimeType")!="application/json":
        raise ValueError("selected schema fields only")
    paths=[k for k in PATHS if k in config]
    if len(paths)!=1:raise ValueError("exactly one schema path")
    path=paths[0]
    value=legacy_projection(config[path]) if path=="responseSchema" else config[path]
    return {"format":FORMAT,"path":path,"schema_sha256":digest(value)}

def pin_check(raw,pin):
    if not HEX.fullmatch(pin) or sha(raw)!=pin:raise ValueError("independent pin mismatch")

def verify(contract,observation,pin):
    pin_check(contract,pin)
    c,o=decode(contract),decode(observation)
    ishash=lambda h:isinstance(h,str) and HEX.fullmatch(h)
    if (not isinstance(c,dict) or set(c)!={"format","approved_sha256","paths"} or c["format"]!=FORMAT
        or not ishash(c["approved_sha256"]) or not isinstance(c["paths"],dict) or set(c["paths"])!=set(PATHS)
        or any(not ishash(h) for h in c["paths"].values())):
        raise ValueError("unsupported selected schema contract")
    if (not isinstance(o,dict) or set(o)!={"format","path","schema_sha256"} or o["format"]!=FORMAT
        or o["path"] not in PATHS or not ishash(o["schema_sha256"])):
        raise ValueError("unsupported selected schema observation")
    return {"matched":c["paths"][o["path"]]==o["schema_sha256"],"path":o["path"],"contract_sha256":pin,
            "observation_sha256":sha(observation),"dispatch_authorized":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="operation",required=True)
    c=sub.add_parser("capture");c.add_argument("approved",type=Path);c.add_argument("--require-source-sha256",required=True);c.add_argument("--out",type=Path,required=True)
    o=sub.add_parser("observe");o.add_argument("selected_config",type=Path);o.add_argument("--out",type=Path,required=True)
    v=sub.add_parser("verify");v.add_argument("contract",type=Path);v.add_argument("observation",type=Path);v.add_argument("--require-contract-sha256",required=True)
    a=p.parse_args()
    try:
        if a.operation=="verify":
            r=verify(read(a.contract),read(a.observation),a.require_contract_sha256);status=int(not r["matched"])
        else:
            obj=capture(read(a.approved),a.require_source_sha256) if a.operation=="capture" else observe(decode(read(a.selected_config)))
            payload=encode(obj)+b"\n"
            with a.out.open("xb") as f:f.write(payload)
            r={"output_sha256":sha(payload),"output_bytes":len(payload),"output_created":True,"dispatch_authorized":False};status=0
    except Exception:p.exit(2,"selected schema contract unavailable\n")
    print(json.dumps(r,sort_keys=True));return status
if __name__=="__main__":raise SystemExit(main())
