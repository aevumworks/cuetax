import json,sys,subprocess,tempfile
from pathlib import Path
from format_receipt import read
from probe_gate import qualify
ROOT=Path(__file__).resolve().parent
def p(a,b,guard="format",fmt="uuid",pointer=""):
    return {"pointer":pointer,"guard":guard,"format":fmt,"positive":a,"negative":b}
def replay():
    uuid="12345678-1234-1234-1234-123456789abc"
    result={}
    cases={
        "date":({"type":"string","format":"date-time"},p("2026-01-02T03:04:05Z","not-date","format","date-time")),
        "uuid":({"type":"string","format":"uuid"},p(uuid,"bad")),
        "email_business_control":({"type":"string","format":"email"},p("a@example.invalid","a@","format","email")),
        "confounded":({"type":"string","minLength":16,"format":"uuid"},p(uuid,"bad")),
        "branch_bypass":({"anyOf":[{"type":"string","format":"uuid"},{"const":"fallback"}]},p(uuid,"fallback")),
        "structure":({"properties":{"a/b~":{"type":"integer"}}},p({"a/b~":2},{"a/b~":"two"},"structure",None,"/a~1b~0")),
    }
    for k,(s,b) in cases.items():result[k]=qualify(s,[b])
    for invalid in (p({"a":1,"b":1},{"a":2,"b":2},"structure",None,"/a"),p({"a":1},{"a":1},"structure",None,"/a"),
                    p({"a":1},{"b":2},"structure",None,"/a"),p([1,2],[2,2],"structure",None,"/00"),p(1,2)):
        try:qualify({},[invalid])
        except ValueError:pass
        else:raise AssertionError("invalid locality accepted")
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);schema=root/"schema.json";probes=root/"probes.json"
        cmd=[sys.executable,"-B",str(ROOT/"probe_gate.py"),str(schema),str(probes)]
        for k,expected in (("uuid",0),("email_business_control",1)):
            s,b=cases[k];schema.write_text(json.dumps(s));probes.write_text(json.dumps([b]))
            out=subprocess.run(cmd,capture_output=True,text=True);assert out.returncode==expected
            assert "a@example.invalid" not in out.stdout and json.loads(out.stdout)==result[k]
        probes.write_text(json.dumps([p({"a":1,"b":1},{"a":2,"b":2},"structure",None,"/a")]))
        assert subprocess.run(cmd,capture_output=True).returncode==2
    return result
if __name__=="__main__":
    if sys.argv[1:] not in (["base"],["date-extra"],["base","--record"],["date-extra","--record"]):raise SystemExit("usage: probe_replay.py base|date-extra")
    extra=sys.argv[1]=="date-extra";r=replay()
    outcomes={k:x["probes"][0]["outcome"] for k,x in r.items()}
    assert outcomes=={"date":"pass" if extra else "negative_accepted","uuid":"pass","email_business_control":"negative_accepted","confounded":"structural_rejection_confounds_format","branch_bypass":"negative_accepted","structure":"pass"}
    if "--record" not in sys.argv:assert r==read(ROOT/("observed-probes-date-extra.json" if extra else "observed-probes-core.json"))
    print(json.dumps(r,indent=2,sort_keys=True))
