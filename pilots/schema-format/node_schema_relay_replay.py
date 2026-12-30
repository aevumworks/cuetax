"""Compare real Node final serialized bytes with independently approved schema."""
import base64,collections,hashlib,json,subprocess
from pathlib import Path
from go_config_schema_review import review
from tool_argument_gate import unique

ROOT=Path(__file__).resolve().parents[2]
TOKENS=("0","-0","1","1.0","1E+000","-1","0.1","0.10000000000000001","1.0000000000000001","1.234567890123456789",
        "1e-300","1e-1000","1e309","9007199254740991","9007199254740992","9007199254740993",
        "9223372036854775807","-9223372036854775809","18446744073709551615","18446744073709551616")
ROUTES=("archived","ordinary","aware","aware_then_ordinary","two_aware","spread","omitted","null")

class NumericToken(str):pass

def lexical(data):
    # Separate from the exact semantic review: only numeric spellings at the
    # two selected pointers in this fixed fictional fixture.
    w=json.loads(data,parse_int=NumericToken,parse_float=NumericToken,object_pairs_hook=unique)
    p=w[0]["tools"]["add"][0]["definition"].get("parameters")
    if not isinstance(p,dict):return False
    v=p["properties"]["id"]
    return (v.get("maximum"),v["enum"][0]) if type(v.get("maximum")) is NumericToken and type(v["enum"][0]) is NumericToken else False

def fixtures():
    items=[]
    for i,t in enumerate(TOKENS):
        param='{"type":"object","properties":{"id":{"maximum":'+t+',"enum":['+t+'],"description":'+json.dumps(t)+'}}}'
        plan='{"schema":"go-config-schema-plan-v1","item_id":"cnfu_example","operation":"add","function_name":"fixture","parameters":'+param+'}'
        wire='[{"id":"cnfu_example","type":"configuration_update","tools":{"add":[{"definition":{"type":"function","name":"fixture","parameters":'+param+'}}]}}]'
        items.append((dict(id=str(i),wire=wire,withMaximum=True),plan.encode(),t))
    # The archived raw Go output from the prior actual SDK serialization is
    # reviewed against its separately pinned plan, not reconstructed.
    examples=ROOT/"examples"
    items.append((dict(id="actual_go",wire=(examples/"go-config-schema-raw.json").read_text(),withMaximum=False),
                  (examples/"go-config-schema-plan.json").read_bytes(),None))
    return items

def replay():
    inputs=fixtures()
    out=subprocess.run(["node",str(Path(__file__).with_name("node_schema_relay.mjs"))],
                       input=json.dumps([x[0] for x in inputs]),capture_output=True,text=True,check=True,timeout=30)
    native=json.loads(out.stdout)
    if [r["id"] for r in native["results"]]!=[x[0]["id"] for x in inputs] or not native["sourceAware"]:
        raise ValueError("native roster/feature mismatch")
    counts={r:collections.Counter() for r in ROUTES};rows=[];go_results={}
    for (_,plan,token),capture in zip(inputs,native["results"]):
        wanted=ROUTES if token is not None else ROUTES[:5]
        if set(capture["routes"])!=set(wanted):raise ValueError("route roster")
        result={}
        for name in wanted:
            wire=base64.b64decode(capture["routes"][name],validate=True)
            r=review(plan,hashlib.sha256(plan).hexdigest(),wire)
            if r["dispatch_authorized"]:raise ValueError("review cannot authorize dispatch")
            entry={"matched":r["matched"],"state":r["state"]}
            if token is not None:
                pair=lexical(wire)
                spelling=pair is not False and all(str(x)==token for x in pair)
                entry["spelling_matches"]=spelling
                counts[name]["semantic"]+=int(r["matched"])
                counts[name]["spelling"]+=int(spelling)
            result[name]=entry
        if token is None:go_results=result
        else:rows.append({"token":token,"routes":result})
    return {"node":native["node"],"source_aware":native["sourceAware"],"default_number_equality":native["defaultEquality"],
            "counts":dict(counts),"cases":rows,"actual_go":go_results}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
