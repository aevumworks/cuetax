import copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from schema_annotation_prepare import prepare
from schema_annotation_receipt import review
ROOT=Path(__file__).resolve().parent
SCHEMA={"type":"object","properties":{"a":{"$ref":"#/$defs/X","description":"A","default":False},
        "b":{"$ref":"#/$defs/X","description":"B","default":True},"c":{"$ref":"#/$defs/X"}},
        "$defs":{"X":{"type":"boolean","description":"shared"}}}
PLAN={"a":{"description":"A","default":False},"b":{"description":"B","default":True}}

class PrepareTests(unittest.TestCase):
    def test_explicit_copy_and_unchanged_other_uses(self):
        before=copy.deepcopy(SCHEMA);r=prepare(SCHEMA,PLAN)
        self.assertEqual(SCHEMA,before)
        self.assertEqual(r["properties"]["a"],{"type":"boolean","description":"A","default":False})
        self.assertEqual(r["properties"]["b"],{"type":"boolean","description":"B","default":True})
        self.assertEqual(r["properties"]["c"],before["properties"]["c"])
        self.assertEqual(r["$defs"],before["$defs"])
    def test_reject_constraint_and_nested_reference_and_wrong_approval(self):
        for edit in ("sibling_constraint","nested_ref","wrong_plan","foreign_ref"):
            s=copy.deepcopy(SCHEMA);p=copy.deepcopy(PLAN)
            if edit=="sibling_constraint":s["properties"]["a"]["const"]=True
            if edit=="nested_ref":s["$defs"]["X"]={"type":"object","properties":{"x":{"$ref":"#/$defs/X"}}}
            if edit=="wrong_plan":p["a"]["default"]=0
            if edit=="foreign_ref":s["properties"]["a"]["$ref"]="other.json"
            with self.subTest(edit=edit),self.assertRaises(ValueError):prepare(s,p)
    def test_native_prepared_capture_preserves_nonannotation_structure(self):
        base=json.loads((ROOT/"schema-annotation-observed.json").read_text())
        fixed=json.loads((ROOT/"schema-annotation-prepared.json").read_text())
        self.assertEqual(len(base["cases"]),6)
        def stripped(v):
            if isinstance(v,dict):return {k:stripped(x) for k,x in v.items() if k not in ("description","title","default")}
            if isinstance(v,list):return list(map(stripped,v))
            return v
        for a,b in zip(base["cases"],fixed["cases"]):
            self.assertEqual(a["plan"],b["plan"])
            self.assertEqual(stripped(a["converted"]),stripped(b["converted"]))
            self.assertEqual(review(a["plan"],a["converted"])["different"],6)
            self.assertTrue(review(b["plan"],b["converted"])["match"])
    def test_cli_both_pins(self):
        with tempfile.TemporaryDirectory() as d:
            s=Path(d)/"s.json";p=Path(d)/"p.json"
            s.write_text(json.dumps(SCHEMA),encoding="utf8");p.write_text(json.dumps(PLAN),encoding="utf8")
            before=s.read_bytes();sp=hashlib.sha256(before).hexdigest();pp=hashlib.sha256(p.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(ROOT/"schema_annotation_prepare.py"),str(s),str(p),"--require-source-sha256",sp,"--require-plan-sha256"]
            for pin,code in ((pp,0),("0"*64,2)):
                r=subprocess.run(cmd+[pin],capture_output=True,timeout=5)
                self.assertEqual(r.returncode,code,r.stderr)
                self.assertEqual(s.read_bytes(),before)
