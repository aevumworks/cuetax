import hashlib,json,sys,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"pilots/schema-format"))
from go_config_schema_review import review

def raw(obj):return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()
def item(schema,op="add",item_id="x",name="f"):
    return {"id":item_id,"type":"configuration_update","tools":{op:[{"definition":{"type":"function","name":name,"parameters":schema}}]}}
class TestReview(unittest.TestCase):
    def setUp(self):
        self.schema={"type":"object","properties":{"id":{"enum":[9007199254740993]}}}
        self.plan={"schema":"go-config-schema-plan-v1","item_id":"x","operation":"add","function_name":"f","parameters":self.schema}
    def call(self,items):
        p=raw(self.plan);return review(p,hashlib.sha256(p).hexdigest(),raw(items))
    def test_exact_and_wrong_numbers(self):
        self.assertTrue(self.call([item(self.schema)])["matched"])
        for v in (9007199254740992,"9007199254740993"):
            r=self.call([item({"type":"object","properties":{"id":{"enum":[v]}}})]);self.assertFalse(r["matched"]);self.assertEqual(r["differences"]["changed"],1)
    def test_null_omitted_and_empty(self):
        self.assertEqual(self.call([item(None)])["state"],"null")
        w=item(self.schema);del w["tools"]["add"][0]["definition"]["parameters"];self.assertEqual(self.call([w])["state"],"omitted")
        self.assertFalse(self.call([item({})])["matched"])
    def test_identity_and_operation(self):
        for w in ([],[item(self.schema,item_id="y")],[item(self.schema,name="other")],[item(self.schema,op="replace")],[item(self.schema),item(self.schema)]):
            with self.assertRaises(ValueError):self.call(w)
        w=item(self.schema);w["tools"]["replace"]=w["tools"]["add"]
        with self.assertRaises(ValueError):self.call([w])
        self.plan["operation"]="replace";self.assertTrue(self.call([item(self.schema,op="replace")])["matched"])
    def test_duplicate_and_bad_pin(self):
        p=raw(self.plan);h=hashlib.sha256(p).hexdigest()
        with self.assertRaises(ValueError):review(p,h,b'[{"id":"x","id":"y"}]')
        with self.assertRaises(ValueError):review(p,"0"*64,raw([item(self.schema)]))
    def test_actual_native_examples(self):
        d=ROOT/"examples";plan=d/"go-config-schema-plan.json";pin=hashlib.sha256(plan.read_bytes()).hexdigest()
        for route,wanted in (("typed",1),("number",1),("raw",0)):
            p=subprocess.run([sys.executable,"-B",str(ROOT/"pilots/schema-format/go_config_schema_review.py"),str(plan),str(d/f"go-config-schema-{route}.json"),"--require-plan-sha256",pin],capture_output=True,text=True)
            self.assertEqual(p.returncode,wanted,p.stderr)
            self.assertIs(json.loads(p.stdout)["matched"],wanted==0)
if __name__=="__main__":unittest.main()
