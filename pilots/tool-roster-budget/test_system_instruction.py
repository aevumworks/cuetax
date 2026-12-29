import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from system_instruction_receipt import review,sha


def raw(x):return json.dumps(x,sort_keys=True).encode()


class SystemInstructionTests(unittest.TestCase):
    def setUp(self):
        self.expected={"role":"user","parts":[{"text":"unique fictional scope"},{"text":"second part"}]}
        self.approved=raw({"request_count":2,"systemInstruction":self.expected})
        self.pin=sha(self.approved)
        self.requests=[{"systemInstruction":copy.deepcopy(self.expected)} for _ in range(2)]
    def check(self,requests):
        return review(self.approved,raw({"requests":requests}),self.pin)
    def test_exact_order_and_all_requests(self):
        self.assertTrue(self.check(self.requests)["matched"])
        self.requests[1]["systemInstruction"]["parts"].reverse()
        r=self.check(self.requests)
        self.assertTrue(r["available"]);self.assertFalse(r["matched"])
        self.assertEqual(r["changed_indices"],[1]);self.assertFalse(r["dispatch_authorized"])
        self.assertNotIn("unique fictional scope",json.dumps(r))
    def test_unavailable_and_invalid_inputs(self):
        self.assertFalse(self.check(self.requests[:1])["available"])
        self.assertFalse(self.check(self.requests+[self.requests[0]])["available"])
        del self.requests[1]["systemInstruction"]
        self.assertEqual(self.check(self.requests)["missing_indices"],[1])
        self.requests[1]["systemInstruction"]=None
        self.assertEqual(self.check(self.requests)["unsupported_indices"],[1])
        self.requests[1]["systemInstruction"]={"role":"user","parts":[{"inlineData":{}}]}
        self.assertFalse(self.check(self.requests)["available"])
        with self.assertRaises(ValueError):review(self.approved,b'{"requests":[],"requests":[]}',self.pin)
        with self.assertRaises(ValueError):review(self.approved,raw({"requests":[]}),"0"*64)
        with self.assertRaises(ValueError):review(self.approved,raw({"requests":None}),self.pin)
    def test_cli_pinned_non_disclosure(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"approved.json";b=Path(td)/"capture.json"
            a.write_bytes(self.approved)
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("system_instruction_receipt.py")),
                 str(a),str(b),"--require-contract-sha256",self.pin]
            for mutation,code in ((None,0),("changed",1),("missing",2)):
                req=copy.deepcopy(self.requests)
                if mutation=="changed":req[1]["systemInstruction"]["parts"][0]["text"]="replacement"
                if mutation=="missing":del req[1]["systemInstruction"]
                b.write_bytes(raw({"requests":req}))
                result=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
                self.assertEqual(result.returncode,code,result.stderr)
                self.assertNotIn("unique fictional scope",result.stdout+result.stderr)
                self.assertEqual(a.read_bytes(),self.approved)
