import json
from pathlib import Path
import unittest
from flat_import_read_receipt import review,raw,sha


class FlatImportReadTests(unittest.TestCase):
    def setUp(self):
        self.graph={"root":"r","max_depth":1,"edges":{"r":["a"],"a":["outside"],"outside":[]},"approved_order":["r","a"]}
        self.p=raw({"graph":self.graph,"max_reads":1,"once_per_document":True})
    def check(self,reads,order=None):
        return review(self.p,raw({"reads":reads,"order":["r","a"] if order is None else order,"trace_complete":True}),sha(self.p))
    def test_emission_does_not_prove_read_scope(self):
        self.assertTrue(self.check(["a"])["matched"])
        r=self.check(["a","outside"])
        self.assertTrue(r["membership_matches"]);self.assertFalse(r["matched"])
        self.assertEqual(r["read_not_emitted"],1);self.assertEqual(r["read_outside_approved_reachability"],1)
        self.assertEqual(self.check(["a","a"])["redundant_reads"],1)
        self.assertEqual(self.check([])["emitted_without_read"],1)
        self.assertTrue(self.check(["r","a"])["supplied_root_reread"])
        self.assertFalse(self.check(["a"],["r"])["matched"])
    def test_incomplete_and_wrong_pin(self):
        with self.assertRaises(ValueError):review(self.p,raw({"order":["r","a"],"reads":["a"],"trace_complete":False}),sha(self.p))
        with self.assertRaises(ValueError):review(self.p,b"{}","0"*64)
    def test_recorded_native_scope_and_order(self):
        rows=json.loads(Path(__file__).with_name("flat-import-read-observed.json").read_text(encoding="utf8"))["rows"]
        self.assertEqual(len(rows),120)
        totals={}
        candidate={(r["name"],r["maxDepth"]):r["order"] for r in rows if r["mode"]=="candidate"}
        for row in rows:
            graph={"root":"root","max_depth":row["maxDepth"],"edges":row["graph"],"approved_order":None}
            p=raw({"graph":graph,"max_reads":len(row["expected"])-1,"once_per_document":True})
            r=review(p,raw({"order":row["order"],"reads":row["reads"],"trace_complete":True}),sha(p))
            key=row["mode"];totals.setdefault(key,[0,0,0]);totals[key][0]+=r["read_calls"]
            totals[key][1]+=r["matched"];totals[key][2]+=r["read_not_emitted"]
            if key in ("cached","earlyBound"):
                self.assertEqual(row["order"],candidate[(row["name"],row["maxDepth"])])
        self.assertEqual(totals["cached"],[69,20,0])
        self.assertEqual(totals["candidate"][0],89)
        self.assertEqual(totals["earlyBound"][0],79)
        self.assertEqual(totals["earlyBound"][2],0)
