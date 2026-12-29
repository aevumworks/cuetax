import itertools
import subprocess
import sys
from tempfile import TemporaryDirectory
import json
from pathlib import Path
import unittest
from flat_import_receipt import expected,review,sha


def raw(x):return json.dumps(x,sort_keys=True).encode()


class FlatImportTests(unittest.TestCase):
    def test_diamond_depth_order_and_duplicate(self):
        p={"root":"r","max_depth":3,"edges":{"r":["a","s"],"a":["b"],"b":["s"],"s":["z"],"z":[]},"approved_order":["r","a","b","s","z"]}
        a=raw(p);pin=sha(a)
        self.assertTrue(review(a,raw({"order":p["approved_order"]}),pin)["matched"])
        self.assertEqual(review(a,raw({"order":["r","a","b","s"]}),pin)["missing_documents"],1)
        self.assertFalse(review(a,raw({"order":["r","s","z","a","b"]}),pin)["approved_order_matches"])
        self.assertEqual(review(a,raw({"order":p["approved_order"]+["z"]}),pin)["duplicate_documents"],1)
        with self.assertRaises(ValueError):review(a,raw({"order":["r"]}),"0"*64)
        p["approved_order"]=None;a=raw(p)
        self.assertTrue(review(a,raw({"order":["r","s","z","a","b"]}),sha(a))["matched"])
    def test_exhaustive_small_cyclic_graphs(self):
        # Independent all-walk reachable-set oracle across every 3-node directed graph.
        nodes=("a","b","c");pairs=list(itertools.product(nodes,repeat=2))
        for mask in range(1<<len(pairs)):
            g={k:[] for k in nodes}
            for i,(a,b) in enumerate(pairs):
                if mask>>i&1:g[a].append(b)
            for depth in range(4):
                reachable={"a"};frontier={"a"}
                for _ in range(depth):
                    frontier={b for a in frontier for b in g[a]};reachable|=frontier
                p={"root":"a","max_depth":depth,"edges":g,"approved_order":None}
                self.assertEqual(set(expected(p)),reachable)
    def test_invalid_graph_or_order(self):
        p={"root":"r","max_depth":1,"edges":{"r":["a"],"a":[]},"approved_order":["r","r"]}
        with self.assertRaises(ValueError):expected(p)
        p["approved_order"]=None;p["edges"]["r"]=["missing"]
        with self.assertRaises(ValueError):expected(p)
    def test_native_recorded_graph_calibration(self):
        recorded=json.loads(Path(__file__).with_name("flat-import-observed.json").read_text(encoding="utf8"))
        rows=recorded["rows"];self.assertEqual(len(rows),80)
        counts={mode:0 for mode in ("original","sourceOrder","depth","candidate")}
        for row in rows:
            p=raw({"root":"root","max_depth":row["maxDepth"],"edges":row["graph"],"approved_order":None})
            result=review(p,raw({"order":row["order"]}),sha(p))
            self.assertEqual(result["matched"],row["exact"])
            counts[row["mode"]]+=result["matched"]
            if row["name"]=="simple":
                p=raw({"root":"root","max_depth":row["maxDepth"],"edges":row["graph"],"approved_order":["root","a","b","c"]})
                self.assertEqual(review(p,raw({"order":row["order"]}),sha(p))["matched"],row["mode"]!="original")
        self.assertEqual(counts,{"original":17,"sourceOrder":17,"depth":18,"candidate":20})
    def test_cli_independent_pin_and_order(self):
        with TemporaryDirectory() as td:
            p=Path(td)/"approved.json";o=Path(td)/"observed.json"
            approved=raw({"root":"r","max_depth":2,"edges":{"r":["a","b"],"a":["c"],"b":[],"c":[]},
                          "approved_order":["r","a","c","b"]})
            p.write_bytes(approved)
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("flat_import_receipt.py")),str(p),str(o),
                 "--require-graph-sha256",sha(approved)]
            for order,code in ((["r","a","c","b"],0),(["r","b","a","c"],1),(["r","a","b"],1)):
                o.write_bytes(raw({"order":order}))
                result=subprocess.run(cmd,capture_output=True,timeout=10)
                self.assertEqual(result.returncode,code,result.stderr)
                self.assertEqual(p.read_bytes(),approved)
            o.write_bytes(b'{"order":[],"order":[]}')
            self.assertEqual(subprocess.run(cmd,capture_output=True,timeout=10).returncode,2)
            self.assertEqual(subprocess.run(cmd[:-1]+["0"*64],capture_output=True,timeout=10).returncode,2)
