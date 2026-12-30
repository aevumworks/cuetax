"""Review one independently approved function schema in a captured configuration update."""
import argparse,hashlib,json
from decimal import InvalidOperation
from pathlib import Path
from tool_argument_gate import decode,differences,read

def sha(raw):return hashlib.sha256(raw).hexdigest()
def fields(o,want):
    if type(o) is not dict or set(o)!=set(want):raise ValueError("unexpected plan fields")
def name(v):
    if type(v) is not str or not 1<=len(v)<=256 or "\x00" in v:raise ValueError("literal identity required")
    return v
def review(plan_raw,pin,wire_raw):
    if sha(plan_raw)!=pin:raise ValueError("approved plan mismatch")
    p=decode(plan_raw);fields(p,("schema","item_id","operation","function_name","parameters"))
    if p["schema"]!="go-config-schema-plan-v1" or p["operation"] not in ("add","replace"):raise ValueError("unsupported plan")
    item_id,fn=name(p["item_id"]),name(p["function_name"])
    # An explicit object schema only: absent, null and object are not interchangeable.
    if type(p["parameters"]) is not dict:raise ValueError("approved schema object required")
    w=decode(wire_raw)
    if type(w) is not list:raise ValueError("serialized input-item list required")
    items=[x for x in w if type(x) is dict and x.get("id")==item_id]
    if len(items)!=1:raise ValueError("one selected item required")
    item=items[0]
    if item.get("type")!="configuration_update" or type(item.get("tools")) is not dict:raise ValueError("selected configuration update required")
    tools=item["tools"];op=p["operation"]
    if type(tools.get(op)) is not list:raise ValueError("requested operation unavailable")
    # Ambiguous repeated definitions across add and replace cannot establish one selected declaration.
    matches=[]
    for k in ("add","replace"):
        if k not in tools:continue
        if type(tools[k]) is not list:raise ValueError("invalid tool update")
        for entry in tools[k]:
            if type(entry) is not dict:raise ValueError("invalid update entry")
            definition=entry.get("definition")
            if type(definition) is dict and definition.get("name")==fn:
                matches.append((k,definition))
    if len(matches)!=1:raise ValueError("ambiguous or unavailable function definition")
    k,d=matches[0]
    if k!=op or d.get("type")!="function":raise ValueError("selected function identity differs")
    if "parameters" not in d:return {"matched":False,"state":"omitted","approved_sha256":pin,"capture_sha256":sha(wire_raw),"dispatch_authorized":False}
    if d["parameters"] is None:return {"matched":False,"state":"null","approved_sha256":pin,"capture_sha256":sha(wire_raw),"dispatch_authorized":False}
    if type(d["parameters"]) is not dict:return {"matched":False,"state":"not_object","approved_sha256":pin,"capture_sha256":sha(wire_raw),"dispatch_authorized":False}
    diff=differences(p["parameters"],d["parameters"])
    return {"matched":not any(diff.values()),"state":"object","differences":diff,"approved_sha256":pin,"capture_sha256":sha(wire_raw),"dispatch_authorized":False,"scope":"selected_function_parameters_only"}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("plan",type=Path);a.add_argument("capture",type=Path);a.add_argument("--require-plan-sha256",required=True);q=a.parse_args()
    try:r=review(read(q.plan),q.require_plan_sha256,read(q.capture))
    except (ValueError,OSError,UnicodeError,RecursionError,InvalidOperation):a.exit(2,"configuration schema evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
