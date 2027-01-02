import json,unittest
from pathlib import Path
from closed_integer_map import encode,decode,decode_json
from closed_object_receipt import inspect_schema
class ClosedMap(unittest.TestCase):
    def test_native_evidence(self):
        for tag in ("3761","3770"):
            d=json.loads(Path(__file__).with_name(f"closed-integer-map-{tag}-observed.json").read_text())
            self.assertTrue(inspect_schema(d["wire_schema"])["accepted"])
            self.assertTrue(inspect_schema(d["tool_schema"])["accepted"])
            rows=d["observations"];self.assertEqual(len(rows),9)
            self.assertEqual(sum(r["accepted"] for r in rows),3)
            self.assertEqual(sum(r["structural_parse"] and not r["accepted"] for r in rows),4)
    def test_roundtrip(self):
        for x in ({},{"编号":9007199254740993,"zero":0,"lower":-9223372036854775808},{"é":1,"é":2}):
            self.assertEqual(decode_json(json.dumps(encode(x))),x)
        with self.assertRaises(ValueError):encode({"k":True})
    def test_reject(self):
        for raw in ('{"entries":[{"key":"x","decimal":"1"},{"key":"x","decimal":"2"}]}',
                    '{"entries":[{"key":"x","decimal":"1","decimal":"2"}]}',
                    '{"entries":[{"key":"x","decimal":"-0"}]}',
                    '{"entries":[{"key":"x","decimal":"9223372036854775808"}]}'):
            with self.assertRaises(ValueError):decode_json(raw)
