"""Verify selected integer maximum constraints across direct local reference uses."""
import argparse,hashlib,json,re
from decimal import Decimal
from pathlib import Path

LIMIT=1_000_000
NAME=re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
REF=re.compile(r"#/\$defs/([A-Za-z0-9_-]{1,80})\Z")

def bound(value):
    if type(value) is Decimal and value.is_finite() and value==value.to_integral_value() and abs(value)<=2**53-1:
        value=int(value)
    if type(value) is not int or abs(value)>2**53-1:
        raise ValueError("bounded integer maximum required")
    return value

def root(schema,keys,kind):
    if type(schema) is not dict or set(schema)!=keys or schema["type"]!=kind:
        raise ValueError("unsupported root schema")
    properties=schema["properties"];required=schema["required"]
    if type(properties) is not dict or not 1<=len(properties)<=128 or any(not NAME.fullmatch(k) for k in properties):
        raise ValueError("bounded simple property roster")
    if type(required) is not list or any(type(x) is not str for x in required) or len(set(required))!=len(required) or set(required)!=set(properties):
        raise ValueError("all selected properties must be required")
    return properties

def direct(schema):
    props=root(schema,{"type","$defs","properties","required"},"object")
    defs=schema["$defs"]
    if type(defs) is not dict or not 1<=len(defs)<=128 or any(not NAME.fullmatch(k) for k in defs):
        raise ValueError("simple local definitions required")
    maxima={}
    for name,value in defs.items():
        if type(value) is not dict or set(value)!={"type","maximum"} or value["type"]!="integer":
            raise ValueError("only direct integer maximum definition")
        maxima[name]=bound(value["maximum"])
    results={};used=set()
    for name,value in props.items():
        if type(value) is not dict or set(value)!={"$ref","maximum"} or type(value["$ref"]) is not str:
            raise ValueError("direct ref with integer maximum sibling required")
        ref=REF.fullmatch(value["$ref"])
        if not ref or ref.group(1) not in maxima:raise ValueError("local reference unavailable")
        target=ref.group(1);used.add(target)
        results[name]=min(maxima[target],bound(value["maximum"]))
    if used!=set(maxima):raise ValueError("unused definitions")
    return results

def legacy(schema):
    if type(schema) is not dict:raise ValueError("schema object")
    clean=dict(schema)
    if "propertyOrdering" in clean:
        order=clean.pop("propertyOrdering")
        if type(order) is not list or any(type(v) is not str for v in order) or len(set(order))!=len(order) or set(order)!=set(clean.get("properties",{})):
            raise ValueError("invalid property ordering")
    props=root(clean,{"type","properties","required"},"OBJECT")
    results={}
    for name,value in props.items():
        if type(value) is not dict or set(value)!={"type","maximum"} or value["type"]!="INTEGER":
            raise ValueError("unsupported legacy property")
        results[name]=bound(value["maximum"])
    return results

def compare(approved,config):
    before=direct(approved)
    if type(config) is not dict or config.get("responseMimeType")!="application/json":
        raise ValueError("selected JSON schema config")
    if set(config)=={"responseMimeType","responseJsonSchema"}:
        after=direct(config["responseJsonSchema"]);route="raw"
    elif set(config)=={"responseMimeType","responseSchema"}:
        after=legacy(config["responseSchema"]);route="legacy"
    else:raise ValueError("one explicit schema route")
    if before.keys()!=after.keys():raise ValueError("property roster differs")
    weakened=sorted(k for k in before if after[k]>before[k]);strengthened=sorted(k for k in before if after[k]<before[k])
    return {"matched":not weakened and not strengthened,"route":route,
            "selected_properties":len(before),"weakened":weakened,"strengthened":strengthened}

def unique(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:raise ValueError("duplicate JSON member")
        obj[key]=value
    return obj
def load(raw):return json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_float=Decimal)
def read(path):
    with path.open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("file budget")
    return raw
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("config",type=Path);p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:
        raw=read(a.approved)
        if hashlib.sha256(raw).hexdigest()!=a.require_approved_sha256:raise ValueError("approval pin")
        result=compare(load(raw),load(read(a.config)))
    except (OSError,ValueError,UnicodeError,TypeError,RecursionError):
        p.exit(2,"reference maximum evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
