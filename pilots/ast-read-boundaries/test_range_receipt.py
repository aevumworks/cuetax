import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

from range_receipt import audit,missing_ranges


def row(first,last,**changes):
    return {"reader":"a","epoch":"1","path":"demo.py","source_sha256":"1"*64,
            "start_line":first,"end_line":last,**changes}


class ReceiptTests(unittest.TestCase):
    def test_gap_and_adjacent_ranges(self):
        self.assertEqual(audit({"request":row(1,6),"delivered":[row(1,2),row(4,6)]})["missing_ranges"],[[3,3]])
        self.assertTrue(audit({"request":row(1,6),"delivered":[row(4,6),row(1,3)]})["covered_by_declared_receipts"])
        self.assertTrue(audit({"request":row(3,4),"delivered":[row(1,6)]})["covered_by_declared_receipts"])
        self.assertEqual(audit({"request":row(1,9),"delivered":[row(4,6)]})["missing_ranges"],[[1,3],[7,9]])

    def test_different_identity_never_covers(self):
        for key,value in (("reader","b"),("epoch","2"),("path","other.py"),("source_sha256","2"*64)):
            self.assertFalse(audit({"request":row(2,3),"delivered":[row(1,4,**{key:value})]})["covered_by_declared_receipts"])

    def test_all_small_interval_sets_match_line_oracle(self):
        intervals=[(a,b) for a in range(1,7) for b in range(a,7)]
        count=0
        for size in range(4):
            for receipts in itertools.combinations(intervals,size):
                seen={x for a,b in receipts for x in range(a,b+1)}
                for a,b in intervals:
                    gaps=missing_ranges(a,b,receipts)
                    actual={x for lo,hi in gaps for x in range(lo,hi+1)}
                    self.assertEqual(actual,set(range(a,b+1))-seen)
                    for (_,end),(start,_) in zip(gaps,gaps[1:]):
                        self.assertGreater(start,end+1)
                    count+=1
        self.assertEqual(count,32802)

    def test_invalid_and_cli(self):
        for bad in (row(0,3),row(3,2),row(True,3),row(1,3,source_sha256="bad"),
                    row(1,3,reader=""),row(1,3,extra=True)):
            with self.assertRaises(ValueError):
                audit({"request":row(1,3),"delivered":[bad]})
        script=Path(__file__).with_name("range_receipt.py")
        def cli(raw):
            return subprocess.run([sys.executable,str(script),"-"],input=raw,text=True,capture_output=True)
        same=cli(json.dumps({"request":row(1,3),"delivered":[row(1,3)]}))
        self.assertEqual(same.returncode,0,same.stderr)
        self.assertNotIn("demo.py",same.stdout)
        partial=cli(json.dumps({"request":row(1,3),"delivered":[]}))
        self.assertEqual(partial.returncode,1,partial.stderr)
        self.assertEqual(json.loads(partial.stdout)["missing_ranges"],[[1,3]])
        invalid=cli('{"request":{},"request":{},"delivered":[]}')
        self.assertEqual(invalid.returncode,2,invalid.stderr)
        self.assertFalse(invalid.stdout)
