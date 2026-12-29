import copy
import hashlib
import json
import tempfile
from pathlib import Path
import subprocess
import sys
import unittest
from schema_semantic_probe_receipt import review

def raw(v):return json.dumps(v,sort_keys=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def roster():
    return raw({"cases":[{"instance":{"x":None},"expected_valid":True},{"instance":{"x":4},"expected_valid":False}]})
def schema(nullable=True,legacy=False):
    key="definitions" if legacy else "$defs"
    return {"type":"object","required":["x"],"additionalProperties":False,key:{"X":{"type":["string","null"] if nullable else "string"}},"properties":{"x":{"$ref":f"#/{key}/X"}}}

class SemanticProbeTests(unittest.TestCase):
    def test_legacy_and_modern_finite_verdicts(self):
        p=roster()
        for legacy in (False,True):
            a=review(raw(schema(True,legacy)),p,sha(p));self.assertTrue(a["matched"])
            b=review(raw(schema(False,legacy)),p,sha(p));self.assertFalse(b["matched"]);self.assertEqual(b["matched_count"],1)
            self.assertEqual(a["schema_projection"],"legacy_definitions_alias_local_subset" if legacy else "draft202012_local_subset")
        self.assertEqual(b["probes"][0]["observed_valid"],False)

    def test_invalid_scope_and_roster(self):
        p=roster()
        for mutant in (
            {"$ref":"https://fixture.invalid/schema"},
            {"$ref":"#/definitions/X","type":"null"},
            {"$ref":"#/definitions/missing"},
            {"$ref":"#/$defs/X"},
        ):
            s=schema(True,True);s["properties"]["x"]=mutant
            with self.assertRaises(ValueError):review(raw(s),p,sha(p))
        for s in (dict(schema(True,True),**{"$defs":{}}),dict(schema(True,True),**{"$schema":"http://json-schema.org/draft-07/schema#"})):
            with self.assertRaises(ValueError):review(raw(s),p,sha(p))
        s=schema(True,True);s["definitions"]["X"]={"$ref":"#/definitions/X"}
        with self.assertRaises(ValueError):review(raw(s),p,sha(p))
        with self.assertRaises(ValueError):review(raw(schema()),p,"0"*64)
        dup=raw({"cases":[{"instance":{"x":None},"expected_valid":True},{"instance":{"x":None},"expected_valid":False}]})
        with self.assertRaises(ValueError):review(raw(schema()),dup,sha(dup))

    def test_no_instance_disclosure_and_cli_exit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/"schema.json";p=root/"probes.json";p.write_bytes(roster())
            cmd=[sys.executable,"-B",str(Path(__file__).with_name("schema_semantic_probe_receipt.py")),str(s),str(p),"--require-probe-sha256",sha(p.read_bytes())]
            for good,n in ((True,0),(False,1)):
                s.write_bytes(raw(schema(good,True)));r=subprocess.run(cmd,capture_output=True,timeout=10)
                self.assertEqual(r.returncode,n,r.stderr)
                self.assertNotIn(b'"instance"',r.stdout);self.assertEqual(json.loads(r.stdout)["matched"],good)
            r=subprocess.run(cmd+["--require-probe-sha256","0"*64],capture_output=True,timeout=10)
            self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
if __name__=="__main__":unittest.main()
