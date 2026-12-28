from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from receipt import review
class Tests(unittest.TestCase):
    def test_canonical_typed_enum_and_alias(self):
        c={"schema":"cuetax.enum-wire-identity.v1","mapping":[{"symbol":"A","wire":10},{"symbol":"B","wire":20}]}
        o={"schema":{"type":"integer","enum":[10,20]},"parsed":[{"wire":10,"symbol":"A"},{"wire":20,"symbol":"B"},{"wire":0,"symbol":"A"}]}
        self.assertTrue(review(c,o)["matched"])
        self.assertFalse(review(c,{**o,"schema":{"type":"string","enum":["10","20"]}})["matched"])
        self.assertFalse(review(c,{**o,"parsed":[{"wire":10,"symbol":"B"},{"wire":20,"symbol":"A"}]})["matched"])
        self.assertFalse(review(c,{**o,"schema":{"type":"integer","enum":[10,10,20]}})["matched"])
    def test_duplicate_wire_ambiguity_and_missing_evidence(self):
        c={"schema":"cuetax.enum-wire-identity.v1","mapping":[{"symbol":"A","wire":"same"},{"symbol":"B","wire":"same"}]}
        o={"schema":{"type":"string","enum":["same"]},"parsed":[{"wire":"same","symbol":"A"}]}
        r=review(c,o);self.assertFalse(r["matched"]);self.assertEqual(r["ambiguous_tokens"],1)
        self.assertEqual(review(c,{**o,"parsed":[]})["missing_parser_observations"],1)
        with self.assertRaises(ValueError):review(c,{**o,"parsed":o["parsed"]*2})
    def test_actual_eight_shapes(self):
        r=json.loads(Path(__file__).with_name("observed.json").read_text())
        self.assertEqual(len(r["cases"]),8)
        self.assertEqual([sum(x[k]["receipt"]["matched"] for x in r["cases"]) for k in ["baseline","option","explicit"]],[1,3,7])
    def test_cli_pins(self):
        with tempfile.TemporaryDirectory() as d:
            c=Path(d)/"c.json";o=Path(d)/"o.json"
            b=json.dumps({"schema":"cuetax.enum-wire-identity.v1","mapping":[{"symbol":"A","wire":"x"}]}).encode()
            c.write_bytes(b);pin=hashlib.sha256(b).hexdigest()
            o.write_text('{"schema":{"type":"string","enum":["x"]},"parsed":[{"wire":"x","symbol":"A"}]}')
            def run(p):return subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("receipt.py")),str(c),str(o),"--require-contract-sha256",p],capture_output=True)
            self.assertEqual(run(pin).returncode,0)
            self.assertEqual(run("0"*64).returncode,2)
            o.write_text('{"schema":{"type":"string","enum":["x"]},"parsed":[{"wire":"x","symbol":"B"}]}')
            self.assertEqual(run(pin).returncode,1)
if __name__=="__main__":unittest.main()
