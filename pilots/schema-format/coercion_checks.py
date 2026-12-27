"""Required native checks; invoked directly in isolated schema replay CI."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from coercion_receipt import compare
from coercion_replay import replay


class CoercionTests(unittest.TestCase):
    def test_frozen_native_matrix(self):
        expected=json.loads(Path(__file__).with_name("observed-coercion.json").read_text())
        self.assertEqual(replay(),expected)
        self.assertEqual(sum(x["cases"] for x in expected),100)
        self.assertEqual(sum(x["schema_lax_disagreements"] for x in expected),27)
        self.assertEqual(sum(x["schema_strict_disagreements"] for x in expected),6)

    def test_strict_agreement_is_not_value_preservation(self):
        cases=[{"json":"9007199254740993","expected_valid":True}]
        out=compare("number",cases,"strict",True)
        self.assertTrue(out["matched"])
        self.assertFalse(out["rows"][0]["strict"]["value_preserved"])
        self.assertFalse(compare("number",cases,"strict",True,True)["matched"])
        cases=[{"json":"1.0","expected_valid":False}]
        self.assertTrue(compare("integer",cases,"strict")["matched"])
        self.assertFalse(compare("integer",cases,"strict",True)["matched"])

    def test_lax_conversion_and_null_control(self):
        cases=[{"json":'"1"',"expected_valid":True}]
        self.assertTrue(compare("integer",cases,"lax")["matched"])
        self.assertFalse(compare("integer",cases,"lax",True)["matched"])
        self.assertFalse(compare("integer",cases,"lax",False,True)["matched"])
        self.assertTrue(compare("nullable-integer",[{"json":"null","expected_valid":True}],"strict",True,True)["matched"])

    def test_redacted_cli_and_invalid_contracts(self):
        script=Path(__file__).with_name("coercion_receipt.py")
        with TemporaryDirectory() as td:
            p=Path(td)/"input.json"
            p.write_text(json.dumps([{"json":'"private-marker"',"expected_valid":True}]))
            cmd=[sys.executable,str(script),str(p),"--type","string","--target","strict","--require-agreement"]
            run=subprocess.run(cmd,capture_output=True)
            self.assertEqual(run.returncode,0)
            self.assertNotIn(b"private-marker",run.stdout+run.stderr)
            self.assertTrue(json.loads(run.stdout)["matched"])
            p.write_text(json.dumps([{"json":'"private-marker"',"expected_valid":False}]))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            for raw in ('[]','[{"json":"NaN","expected_valid":true}]',
                        '[{"json":"1e309","expected_valid":true}]',
                        '[{"json":"1","json":"2","expected_valid":true}]',
                        '[{"json":"[1]","expected_valid":true}]',
                        '[{"json":"1","expected_valid":1}]'):
                p.write_text(raw)
                run=subprocess.run(cmd,capture_output=True)
                self.assertEqual(run.returncode,2,raw)
                self.assertEqual(run.stdout,b"")


if __name__=="__main__":unittest.main(verbosity=2)
