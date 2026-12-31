import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from schema_annotation_receipt import review
ROOT=Path(__file__).resolve().parent
class AnnotationTest(unittest.TestCase):
    def test_actual_capture(self):
        data=json.loads((ROOT/"schema-annotation-observed.json").read_text())
        self.assertEqual([r["kind"] for r in data["cases"]],["string","boolean","integer","number","object","array"])
        for case in data["cases"]:
            r=review(case["plan"],case["converted"])
            self.assertEqual((r["checked"],r["different"]),(10,6))
            self.assertEqual({x["property"] for x in r["rows"] if not x["match"]},{"home","work"})
            self.assertEqual(r["different"],case["different"])
    def test_literal_types_and_missing_fields(self):
        p={"a":{"default":False},"b":{"default":None},"c":{"default":0}}
        r=review(p,{"properties":{"a":{"default":0},"b":{},"c":{"default":0}}})
        self.assertEqual([x["match"] for x in r["rows"]],[False,False,True])
        self.assertEqual([x["present"] for x in r["rows"]],[True,False,True])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"plan.json";o=Path(td)/"out.json"
            p.write_text(json.dumps({"a":{"title":"specific","default":""}}),encoding="utf8")
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for fields,code in [({"title":"specific","default":""},0),({"title":"shared"},1)]:
                o.write_text(json.dumps({"properties":{"a":fields}}),encoding="utf8");before=o.read_bytes()
                for approval,expected in ((pin,code),("0"*64,2)):
                    r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"schema_annotation_receipt.py"),str(p),str(o),"--require-plan-sha256",approval],capture_output=True,timeout=5)
                    self.assertEqual(r.returncode,expected,r.stderr)
                    self.assertEqual(o.read_bytes(),before)
