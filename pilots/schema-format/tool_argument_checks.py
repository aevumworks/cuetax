"""Independent nested/exact-number and CLI controls for tool argument receipts."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from pydantic import BaseModel,ConfigDict
from tool_argument_gate import review


class Nested(BaseModel):
    model_config=ConfigDict(extra="forbid")
    task_id:int
    value:float

class Tool(BaseModel):
    model_config=ConfigDict(extra="forbid")
    items:list[Nested]
    enabled:bool


SCHEMA=json.dumps(Tool.model_json_schema()).encode()
GOOD=b'{"items":[{"task_id":9007199254740993,"value":0.123456789012345678901234567890}],"enabled":true}'


class ToolArgumentTests(unittest.TestCase):
    def test_generated_nested_exact_numeric_gate(self):
        self.assertTrue(review(SCHEMA,GOOD,GOOD)["matched"])
        changed=GOOD.replace(b"9007199254740993",b"9007199254740992")
        r=review(SCHEMA,GOOD,changed)
        self.assertTrue(r["arguments_valid"]);self.assertTrue(r["parsed_valid"])
        self.assertEqual(r["differences"],{"missing":0,"added":0,"changed":1})
        self.assertFalse(r["matched"])
        rounded=GOOD.replace(b"0.123456789012345678901234567890",b"0.12345678901234568")
        self.assertFalse(review(SCHEMA,GOOD,rounded)["matched"])
        equal=GOOD.replace(b"0.123456789012345678901234567890",b"0.12345678901234567890123456789")
        self.assertTrue(review(SCHEMA,GOOD,equal)["matched"])
        integral=GOOD.replace(b"9007199254740993",b"9007199254740993.0")
        self.assertTrue(review(SCHEMA,GOOD,integral)["matched"])

    def test_nested_duplicate_types_and_array_order(self):
        for raw in (GOOD.replace(b'"task_id":9007199254740993',b'"task_id":1,"task_id":2'),
                    GOOD.replace(b"9007199254740993",b"true"),
                    GOOD.replace(b'"enabled":true',b'"enabled":1'),
                    GOOD.replace(b"0.123456789012345678901234567890",b"1e9999"),
                    GOOD.replace(b'"enabled":true',b'"enabled":true,"extra":null')):
            self.assertFalse(review(SCHEMA,raw)["matched"])
        a=b'{"items":[{"task_id":1,"value":1},{"task_id":2,"value":2}],"enabled":true}'
        b=b'{"items":[{"task_id":2,"value":2},{"task_id":1,"value":1}],"enabled":true}'
        self.assertEqual(review(SCHEMA,a,b)["differences"]["changed"],4)

    def test_exact_decimal_constraint(self):
        s=b'{"type":"object","properties":{"x":{"type":"number","minimum":0.10000000000000000000000000001}},"required":["x"]}'
        self.assertFalse(review(s,b'{"x":0.1}')["matched"])
        self.assertTrue(review(s,b'{"x":0.10000000000000000000000000001}')["matched"])

    def test_schema_scope_and_pin(self):
        pin=hashlib.sha256(SCHEMA).hexdigest()
        self.assertTrue(review(SCHEMA,GOOD,GOOD,pin)["matched"])
        self.assertFalse(review(SCHEMA,GOOD,GOOD,"0"*64)["matched"])
        for bad in (
            {"type":"object","properties":{"x":{"$ref":"https://fixture.invalid/s"}}},
            {"type":"object","properties":{"x":{"type":"string","pattern":"."}}},
            {"type":"object","$defs":{"n":{"$ref":"#/$defs/n"}},"properties":{"x":{"$ref":"#/$defs/n"}}},
            {"type":"object","$id":"https://fixture.invalid/"},
            {"type":"object","$schema":"http://json-schema.org/draft-07/schema#"}):
            with self.assertRaises(ValueError):
                review(json.dumps(bad).encode(),GOOD)

    def test_cli_redacts_and_preserves_inputs(self):
        script=Path(__file__).with_name("tool_argument_gate.py")
        with TemporaryDirectory() as td:
            s=Path(td)/"s.json";a=Path(td)/"a.json";b=Path(td)/"b.json"
            s.write_bytes(SCHEMA)
            a.write_bytes(GOOD);b.write_bytes(GOOD)
            cmd=[sys.executable,str(script),str(s),str(a),"--parsed",str(b)]
            r=subprocess.run(cmd,capture_output=True);self.assertEqual(r.returncode,0,r.stderr)
            self.assertNotIn(b"task_id",r.stdout+r.stderr)
            self.assertNotIn(b"9007199254740993",r.stdout+r.stderr)
            self.assertEqual((s.read_bytes(),a.read_bytes(),b.read_bytes()),(SCHEMA,GOOD,GOOD))
            b.write_bytes(GOOD.replace(b"9007199254740993",b"9007199254740992"))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            s.write_bytes(b'{"$ref":"https://fixture.invalid/"}')
            r=subprocess.run(cmd,capture_output=True);self.assertEqual(r.returncode,2)
            self.assertEqual(r.stdout,b"")


if __name__=="__main__":unittest.main(verbosity=2)
