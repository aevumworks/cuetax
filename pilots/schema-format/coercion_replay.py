"""Frozen, non-private scalar JSON probes and actual independent validator results."""
import json
from pathlib import Path
from coercion_receipt import compare,TYPES

VALUES=["0","1","1.0","1e0","1.5","true","false",'"1"','"true"','"false"','"0"','"01"','" 1 "',
        "null","{}","[]",'"hello"',"9007199254740993","9007199254740992","-0.0"]

def replay():
    rows=[]
    for name in TYPES:
        observed=compare(name,[{"json":v,"expected_valid":True} for v in VALUES],"strict")
        rows.append({"type":name,"schema":observed["schema"],"cases":len(VALUES),
                     "schema_lax_disagreements":observed["schema_lax_disagreements"],
                     "schema_strict_disagreements":observed["schema_strict_disagreements"],
                     "lax_value_changes":sum(r["lax"]["value_preserved"] is False for r in observed["rows"]),
                     "strict_value_changes":sum(r["strict"]["value_preserved"] is False for r in observed["rows"]),
                     "verdicts":[[r["schema_accepted"],r["lax"]["accepted"],r["strict"]["accepted"],
                                  r["lax"]["value_preserved"],r["strict"]["value_preserved"]] for r in observed["rows"]]})
    return rows

if __name__=="__main__":
    actual=replay()
    observed=Path(__file__).with_name("observed-coercion.json")
    assert actual==json.loads(observed.read_text(encoding="utf-8"))
    print(json.dumps(actual,sort_keys=True))
