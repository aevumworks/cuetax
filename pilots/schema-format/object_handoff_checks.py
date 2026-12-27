"""Native handoff gate checks, required in isolated schema CI."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from object_handoff_receipt import compare
from object_handoff_replay import FIELDS,replay


class ObjectHandoffTests(unittest.TestCase):
    def test_frozen_actual_matrix(self):
        expected=json.loads(Path(__file__).with_name("observed-object-handoff.json").read_text())
        self.assertEqual(replay(),expected)
        all_rows=[r for cell in expected for r in cell["rows"]]
        dumps=[d for r in all_rows for d in r["dumps"].values()]
        self.assertEqual((len(all_rows),sum(r["native_accepted"] for r in all_rows),len(dumps)),(48,31,124))
        self.assertEqual(sum(not d["schema_accepted"] for d in dumps),25)
        self.assertEqual(sum(d["missing"]>0 for d in dumps),37)

    def test_required_null_survives_default_not_exclude_none(self):
        cases=[{"json":'{"id":1,"note":null}',"expected_valid":True}]
        good=compare(FIELDS,cases,"forbid","strict","default",True,True)
        wrong=compare(FIELDS,cases,"forbid","strict","none",True,True)
        self.assertTrue(good["matched"])
        self.assertFalse(wrong["matched"])
        d=wrong["rows"][0]["dumps"]["none"]
        self.assertEqual(d["required_missing"],1)
        self.assertFalse(d["schema_accepted"])
        self.assertFalse(compare(FIELDS,cases,"forbid","strict","default",True,True,True)["matched"])
        self.assertTrue(compare(FIELDS,cases,"forbid","strict","unset",True,True,True)["matched"])

    def test_explicit_defaults_and_unknown_fields(self):
        c=[{"json":'{"id":1,"note":null,"limit":10,"enabled":false}',"expected_valid":True}]
        out=compare(FIELDS,c,"forbid","strict","defaults",True,True)
        self.assertFalse(out["matched"])
        self.assertEqual(out["rows"][0]["dumps"]["defaults"]["missing"],2)
        self.assertTrue(out["rows"][0]["dumps"]["defaults"]["schema_accepted"])
        c=[{"json":'{"id":1,"note":null,"private_field":"private_value"}',"expected_valid":True}]
        ignored=compare(FIELDS,c,"ignore","strict","default",True,True)
        self.assertTrue(ignored["rows"][0]["schema_input_accepted"])
        self.assertFalse(ignored["matched"])
        self.assertTrue(compare(FIELDS,c,"allow","strict","unset",True,True,True)["matched"])

    def test_cli_redaction_and_invalid_contract(self):
        script=Path(__file__).with_name("object_handoff_receipt.py")
        with TemporaryDirectory() as td:
            f=Path(td)/"fields.json";c=Path(td)/"cases.json"
            f.write_text(json.dumps(FIELDS))
            c.write_text(json.dumps([{"json":'{"id":1,"note":null,"private_field":"private_value"}',
                                      "expected_valid":True}]))
            cmd=[sys.executable,str(script),str(f),str(c),"--extra","ignore","--target","strict",
                 "--dump","default","--require-preservation"]
            p=subprocess.run(cmd,capture_output=True);self.assertEqual(p.returncode,1)
            self.assertNotIn(b"private_field",p.stdout+p.stderr)
            self.assertNotIn(b"private_value",p.stdout+p.stderr)
            for spec in ({"model_dump":{"type":"integer","required":True}},
                         {"id":{"type":"integer","default":"1"}}):
                f.write_text(json.dumps(spec));self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            f.write_text(json.dumps(FIELDS))
            c.write_text(json.dumps([{"json":'{"id":1,"id":2,"note":null}',"expected_valid":True}]))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)


if __name__=="__main__":unittest.main(verbosity=2)
