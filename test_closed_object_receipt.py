import json,unittest
from pathlib import Path
from closed_object_receipt import inspect_schema
class ClosedObjectTest(unittest.TestCase):
    def test_actual_sdk(self):
        for tag in ("3761","3770"):
            rows=json.loads(Path(__file__).with_name(f"closed-object-{tag}-observed.json").read_text())["observations"]
            self.assertEqual(len(rows),14)
            self.assertEqual(sum(not r["receipt"]["accepted"] for r in rows),6)
            for r in rows:
                self.assertEqual(inspect_schema(r["tool"]),r["receipt"])
                self.assertEqual(inspect_schema(r["wire"]),r["receipt"])
    def test_schema_nodes_not_annotations(self):
        x={"type":"object","properties":{"hello":{"type":"string","default":{"type":"object"}}},"required":["hello"],"additionalProperties":False}
        self.assertTrue(inspect_schema(x)["accepted"])
        x["required"]=[]
        self.assertEqual(inspect_schema(x)["issues"][0]["kind"],"required_roster")
        x["required"]=["hello"];x["properties"]["hello"]={"$ref":"#/$defs/Missing"}
        self.assertEqual(inspect_schema(x)["issues"][0]["kind"],"unresolved_reference")
    def test_nested_and_map(self):
        x={"type":"object","additionalProperties":False,"properties":{"x":{"type":"array","items":{"type":"object","additionalProperties":{"type":"integer"}}}},"required":["x"]}
        self.assertEqual(inspect_schema(x)["issues"],[dict(path=["properties","x","items"],kind="typed_open")])
