"""Actual native object acceptance and serialization controls."""
import json
from pathlib import Path
from object_handoff_receipt import compare

FIELDS={"id":{"type":"integer","required":True},
        "note":{"type":"nullable-string","required":True},
        "limit":{"type":"integer","default":10},
        "enabled":{"type":"boolean","default":False}}
VALUES=[
 {"id":1,"note":None},
 {"id":1,"note":"ok"},
 {"id":1,"note":None,"limit":10,"enabled":False},
 {"id":1,"note":None,"limit":12,"enabled":True},
 {"id":1,"note":None,"extra_marker":"fixture"},
 {"id":1},
 {"id":"1","note":None},
 {"id":1,"note":5},
]
def replay():
    results=[]
    for extra in ("ignore","allow","forbid"):
        for target in ("lax","strict"):
            out=compare(FIELDS,[{"json":json.dumps(x),"expected_valid":True} for x in VALUES],
                        extra,target,"default")
            results.append(out)
    return results

if __name__=="__main__":
    actual=replay()
    expected=json.loads(Path(__file__).with_name("observed-object-handoff.json").read_text())
    assert actual==expected
    print(json.dumps(actual,sort_keys=True))
