import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from slot_ledger_receipt import review
from missing_panel_bounds import bounds


def attempt(id,state,score):
    return {"id":id,"state":state,"score":score,"reason":"fictional control","evidence_sha256":hashlib.sha256(id.encode()).hexdigest()}


class SlotLedgerTests(unittest.TestCase):
    def fixture(self):
        p={"blocks":[{"id":"first","A":"r1","B":"r2","C":"r3"},{"id":"second","A":"r4","B":"r5","C":"r6"}],
           "score_max":8,"threshold":2,"replacement_policy":"one_technical_retry"}
        o=[{"slot":f"r{i}","attempts":[attempt(f"a{i}","scored",v)]}
           for i,v in enumerate([7,6,4,7,0,5],1)]
        o[4]["attempts"]=[attempt("a5","technical_unscored",None)]
        return p,o

    def run_review(self,p,o):
        a=json.dumps(p).encode();b=json.dumps(o).encode()
        return review(a,b,hashlib.sha256(a).hexdigest())

    def test_missing_roster_distinct_from_unknown_score(self):
        p,o=self.fixture();r=self.run_review(p,o)
        self.assertEqual(r["panel"],[[7,6,4],[7,None,5]])
        self.assertEqual(r["bounds"],bounds(r["panel"],2,8))
        self.assertFalse(r["randomization_or_blinding_proven"])
        o[4]["attempts"]=[]
        self.assertEqual(self.run_review(p,o)["panel"],r["panel"])
        absent=self.run_review(p,o[:4]+o[5:])
        self.assertEqual(absent["missing_slots"],["r5"])
        self.assertIsNone(absent["bounds"])

    def test_only_predeclared_unscored_retry(self):
        p,o=self.fixture()
        for score in range(9):
            o[4]["attempts"]=[attempt("a5","technical_unscored",None),
                              attempt("retry","scored",score)]
            r=self.run_review(p,o)
            self.assertEqual(r["panel"][1][1],score)
            self.assertEqual(r["attempt_count"],7)
        o[4]["attempts"][0]=attempt("a5","scored",0)
        with self.assertRaises(ValueError):self.run_review(p,o)
        o[4]["attempts"][0]=attempt("a5","technical_unscored",None)
        p["replacement_policy"]="none"
        with self.assertRaises(ValueError):self.run_review(p,o)

    def test_duplicate_attempt_and_pinned_cli(self):
        p,o=self.fixture()
        o[4]["attempts"][0]["id"]="a4"
        with self.assertRaises(ValueError):self.run_review(p,o)
        p,o=self.fixture()
        with tempfile.TemporaryDirectory() as t:
            a,b=Path(t)/"plan.json",Path(t)/"ledger.json"
            a.write_text(json.dumps(p));b.write_text(json.dumps(o));raw=a.read_bytes()
            cmd=[sys.executable,"-O","-S","-B",str(Path(__file__).with_name("slot_ledger_receipt.py")),
                 str(a),str(b),"--require-plan-sha256"]
            pin=hashlib.sha256(raw).hexdigest()
            result=subprocess.run(cmd+[pin],capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout),self.run_review(p,o))
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True,timeout=10).returncode,2)
            self.assertEqual(a.read_bytes(),raw)
