import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from receipt import plan, review, sha


def raw(x): return json.dumps(x,sort_keys=True).encode()

def body(names):
    return raw({"tools":[{"functionDeclarations":[{"name":n} for n in names]}]})


class ToolRosterTests(unittest.TestCase):
    def setUp(self):
        self.c=raw({"max_declarations":4,"groups":[
            {"required":False,"names":["x","y","z"]},
            {"required":False,"names":["a","b"]},
            {"required":True,"names":["read","verify"]},
            {"required":False,"names":["single"]}]})
        self.p=sha(self.c)
    def test_mandatory_atomic_and_order(self):
        r=plan(self.c,self.p)
        self.assertEqual(r["selected"],["a","b","read","verify"])
        self.assertEqual(r["omitted_groups"],[0,3])
        self.assertTrue(review(self.c,body(r["selected"]),self.p)["matched"])
        for names in (["a","b","read"],["a","b","read","read"],["x","y","z","read"],
                      ["read","verify","a","b"],["a","b","read","verify","single"]):
            self.assertFalse(review(self.c,body(names),self.p)["matched"])
        duplicate=review(self.c,body(["a","b","read","verify","read"]),self.p)
        self.assertIn("duplicate_declaration_names",duplicate["violations"])
        self.assertIn("declaration_budget_exceeded",duplicate["violations"])
        self.assertFalse(duplicate["dispatch_authorized"])
        split=raw({"tools":[{"functionDeclarations":[{"name":n}]} for n in r["selected"]]})
        self.assertTrue(review(self.c,split,self.p)["matched"])
    def test_invalid_contract_and_unsupported_wire(self):
        for contract in (
            {"max_declarations":1,"groups":[{"required":True,"names":["a","b"]}]},
            {"max_declarations":4,"groups":[{"required":True,"names":["a","a"]}]},
            {"max_declarations":4,"groups":[{"required":True,"names":["a"]},{"required":False,"names":["a"]}]},
            {"max_declarations":True,"groups":[]}
        ):
            c=raw(contract)
            with self.assertRaises(ValueError):plan(c,sha(c))
        for invalid in (b'{"tools":[],"tools":[]}',raw({"tools":[{"googleSearch":{}}]}),
                        raw({"tools":[{"functionDeclarations":[{"name":"?"}]}]})):
            with self.assertRaises(ValueError):review(self.c,invalid,self.p)
        with self.assertRaises(ValueError):plan(self.c,"0"*64)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);a=root/"contract.json";b=root/"body.json"
            a.write_bytes(self.c);b.write_bytes(body(["a","b","read","verify"]))
            args=[sys.executable,"-S","-B",str(Path(__file__).with_name("receipt.py")),str(a),str(b),
                  "--require-contract-sha256",self.p]
            p=subprocess.run(args,capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertTrue(json.loads(p.stdout)["matched"])
            b.write_bytes(body(["a","b","read"]))
            p=subprocess.run(args,capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,1,p.stderr)
            p=subprocess.run(args[:-1]+["0"*64],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,2)
