import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from declaration_receipt import review,sha


def raw(x):return json.dumps(x,sort_keys=True).encode()


class DeclarationTests(unittest.TestCase):
    def setUp(self):
        self.plan=raw({"max_declarations":2,"groups":[{"required":True,"names":["a","b"]}]})
        self.pin=sha(self.plan)
        self.expected=[{"name":"a","description":"fixture","parameters_json_schema":{
            "type":"object","minimum":9007199254740993}},
            {"name":"b","response_json_schema":{"type":"string"}}]
        self.approved=raw(self.expected);self.ap=sha(self.approved)
    def check(self,items):
        return review(self.plan,self.approved,raw({"tools":[{"functionDeclarations":items}]}),self.pin,self.ap)
    def test_name_roster_not_declaration_identity(self):
        self.assertTrue(self.check(self.expected)["matched"])
        for key,value,category in (
            ("description","replacement","description"),
            ("parameters_json_schema",{"type":"object","minimum":9007199254740992},"parameters"),
            ("response_json_schema",{"type":"boolean"},"response"),
            ("behavior","changed","other")):
            x=copy.deepcopy(self.expected);x[0 if category!="response" else 1][key]=value
            report=self.check(x)
            self.assertTrue(report["roster_matches"])
            self.assertFalse(report["matched"])
            self.assertEqual(report["changed_declarations"],1)
            self.assertEqual(report["changed_fields"][category],1)
        swapped=[self.expected[1],self.expected[0]]
        self.assertFalse(self.check(swapped)["roster_matches"])
        self.assertIsNone(self.check(swapped)["changed_fields"])
        self.assertFalse(self.check(swapped)["dispatch_authorized"])
    def test_pin_duplicate_exact_number_and_cli(self):
        body=raw({"tools":[{"functionDeclarations":self.expected}]})
        with self.assertRaises(ValueError):review(self.plan,self.approved,body,self.pin,"0"*64)
        with self.assertRaises(ValueError):review(self.plan,b'[{"name":"b"},{"name":"a"}]',body,
                                                 self.pin,sha(b'[{"name":"b"},{"name":"a"}]'))
        duplicate=b'{"tools":[{"functionDeclarations":[{"name":"a","name":"a"},{"name":"b"}]}]}'
        with self.assertRaises(ValueError):review(self.plan,self.approved,duplicate,self.pin,self.ap)
        # Independent exact decimal comparison must not round adjacent lexemes.
        a=b'[{"name":"a","parameters_json_schema":{"minimum":0.123456789012345678901}},{"name":"b"}]'
        b=b'{"tools":[{"functionDeclarations":[{"name":"a","parameters_json_schema":{"minimum":0.123456789012345678902}},{"name":"b"}]}]}'
        self.assertFalse(review(self.plan,a,b,self.pin,sha(a))["matched"])
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=root/"plan.json";q=root/"approved.json";r=root/"actual.json"
            p.write_bytes(self.plan);q.write_bytes(self.approved);r.write_bytes(body)
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("declaration_receipt.py")),
                 str(p),str(q),str(r),"--require-roster-sha256",self.pin,"--require-declaration-sha256",self.ap]
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertTrue(json.loads(result.stdout)["matched"])
            r.write_bytes(body.replace(b"fixture",b"changed"))
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,1,result.stderr)
            result=subprocess.run(cmd[:-1]+["0"*64],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,2)
            self.assertEqual(q.read_bytes(),self.approved)
