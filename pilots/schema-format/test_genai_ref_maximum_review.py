import unittest,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from genai_ref_maximum_review import compare,load
def source(shared=20,local=10):
    return {"type":"object","$defs":{"V":{"type":"integer","maximum":shared}},"properties":{"x":{"$ref":"#/$defs/V","maximum":local}},"required":["x"]}
def raw(s):return {"responseMimeType":"application/json","responseJsonSchema":s}
def legacy(n):return {"responseMimeType":"application/json","responseSchema":{"type":"OBJECT","properties":{"x":{"type":"INTEGER","maximum":n}},"required":["x"]}}
class RefMax(unittest.TestCase):
    def test_both_constraints(self):
        for a in (source(20,10),source(10,20)):
            self.assertTrue(compare(a,raw(a))["matched"])
            self.assertTrue(compare(a,legacy(10))["matched"])
            self.assertEqual(compare(a,legacy(20))["weakened"],["x"])
            self.assertEqual(compare(a,legacy(5))["strengthened"],["x"])
        self.assertTrue(compare(source(),load(b'{"responseMimeType":"application/json","responseSchema":{"type":"OBJECT","properties":{"x":{"type":"INTEGER","maximum":10.0}},"required":["x"]}}'))["matched"])
    def test_scope(self):
        for s in (dict(source(),additionalProperties=False),source(True,10),dict(source(),required=[])):
            with self.assertRaises(ValueError):compare(s,raw(s))
        with self.assertRaises(ValueError):compare(source(),{"responseMimeType":"application/json","responseSchema":{},"responseJsonSchema":source()})
    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            a=Path(folder)/"approved";b=Path(folder)/"captured";a.write_text(json.dumps(source()));b.write_text(json.dumps(legacy(10)))
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            def run(h):return subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("genai_ref_maximum_review.py")),str(a),str(b),"--require-approved-sha256",h],capture_output=True).returncode
            self.assertEqual(run(pin),0);self.assertEqual(run("0"*64),2)
            b.write_text(json.dumps(legacy(20)));self.assertEqual(run(pin),1)
if __name__=="__main__":unittest.main()
