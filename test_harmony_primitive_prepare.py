from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from harmony_primitive_prepare import prepare


class HarmonyPrimitiveTests(unittest.TestCase):
    def test_selected_values_and_source_unchanged(self):
        s={"type":"object","properties":{
            "a":{"anyOf":[{"type":"string"},{"type":"null"}]},
            "b":{"$ref":"#/$defs/B"},
            "untouched":{"type":"array","items":{"anyOf":[{"type":"number"},{"type":"null"}]}}
        },"$defs":{"B":{"type":"boolean"}},"required":["a","b"]}
        old=deepcopy(s)
        out=prepare(s,["a","b"])
        self.assertEqual(s,old)
        self.assertEqual(out["properties"]["a"],{"type":["string","null"]})
        self.assertEqual(out["properties"]["b"],{"type":"boolean"})
        self.assertEqual(out["properties"]["untouched"],s["properties"]["untouched"])
        self.assertEqual(out["required"],s["required"])

    def test_single_null_is_rendered_as_type_array(self):
        for prop in ({"type":"null"},{"type":["null"]},{"$ref":"#/$defs/N"},{"anyOf":[{"type":"null"}]}):
            s={"type":"object","properties":{"v":prop},"$defs":{"N":{"type":"null"}}}
            self.assertEqual(prepare(s,["v"])["properties"]["v"],{"type":["null"]})

    def test_refuse_unsupported_selected_property(self):
        for prop in (
            {"$ref":"https://example.invalid/schema"},
            {"$ref":"#/$defs/missing"},
            {"$ref":"#/$defs/B","minimum":0},
            {"anyOf":[{"type":"string","minLength":2},{"type":"null"}]},
            {"oneOf":[{"type":"string"},{"type":"null"}]},
            {"type":"array","items":{"type":"number"}},
            {"type":"object","properties":{}},
            {"type":["string","string"]},
        ):
            with self.subTest(prop=prop),self.assertRaises(ValueError):
                prepare({"type":"object","properties":{"v":prop},"$defs":{"B":{"type":"integer"}}},["v"])

    def test_cli_pin_and_strict_json(self):
        script=Path(__file__).with_name("harmony_primitive_prepare.py")
        with TemporaryDirectory() as tmp:
            src=Path(tmp)/"source.json"
            raw=b'{"type":"object","properties":{"v":{"anyOf":[{"type":"string"},{"type":"null"}]}}}'
            src.write_bytes(raw)
            def call(pin):
                return subprocess.run([sys.executable,"-S","-B",str(script),str(src),
                                       "--require-source-sha256",pin,"--property","v"],
                                      capture_output=True)
            pin=hashlib.sha256(raw).hexdigest()
            good=call(pin)
            self.assertEqual(good.returncode,0)
            self.assertEqual(json.loads(good.stdout)["properties"]["v"],{"type":["string","null"]})
            self.assertEqual(src.read_bytes(),raw)
            self.assertEqual(call("0"*64).returncode,2)
            precise=b'{"type":"object","properties":{"v":{"type":"string"},"other":{"minimum":1.12345678901234567890123456789,"maximum":1e309}}}'
            src.write_bytes(precise)
            result=call(hashlib.sha256(precise).hexdigest())
            self.assertEqual(result.returncode,0)
            self.assertEqual(json.loads(result.stdout,parse_float=Decimal),
                             json.loads(precise,parse_float=Decimal))

            for invalid in (b'{"type":"object","type":"object","properties":{}}',
                            b'{"type":"object","properties":{"v":{"type":"string"}},"x":NaN}',
                            b'{"type":"object","properties":{"v":{"type":"string"}},"x":1e9999999999999999999999999999}'):
                src.write_bytes(invalid)
                self.assertEqual(call(hashlib.sha256(invalid).hexdigest()).returncode,2)


if __name__=="__main__":
    unittest.main()
