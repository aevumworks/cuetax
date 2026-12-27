"""Required native offline SDK tests."""
import json
from pathlib import Path
import unittest

from sdk_tool_replay import replay,argument_guard


class SDKToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results=replay()
        cls.rows={r["case"]:r for r in cls.results["cases"]}

    def test_frozen_wire_and_actual_mock_requests(self):
        expected=json.loads(Path(__file__).with_name("observed-sdk-tool.json").read_text())
        self.assertEqual(self.results,expected)
        self.assertTrue(self.results["strict"])
        self.assertEqual(sum(r[m]["mock_requests"] for r in self.rows.values() for m in ("typed","raw")),18)

    def test_schema_gate_is_independent_of_parser(self):
        self.assertEqual(sum(r["raw_guard"] for r in self.rows.values()),2)
        self.assertEqual(sum(r["typed"]["native_accepted"] for r in self.rows.values()),5)
        self.assertEqual(sum(r["raw"]["native_accepted"] for r in self.rows.values()),8)
        for mode in ("typed","raw"):
            self.assertEqual(sum(r[mode]["exact_argument_gate"] for r in self.rows.values()),2)
        self.assertTrue(self.rows["missing_declared_required_default"]["typed"]["parsed_schema_accepted"])
        self.assertFalse(self.rows["missing_declared_required_default"]["typed"]["parsed_fields_preserved"])
        self.assertFalse(self.rows["quoted_integer"]["typed"]["parsed_fields_preserved"])
        self.assertTrue(self.rows["unexpected_extra"]["raw"]["native_accepted"])

    def test_duplicate_and_invalid_raw_guards(self):
        schema=self.results["wire_schema"]
        for raw in ('{"id":1,"id":2,"note":null,"limit":10}',
                    '{"id":NaN,"note":null,"limit":10}',
                    '{"id":1e309,"note":null,"limit":10}', '{"id":'):
            with self.subTest(raw=raw):
                self.assertEqual(argument_guard(raw,schema),(None,False))
        self.assertTrue(self.rows["duplicate_key"]["typed"]["native_accepted"])
        self.assertFalse(self.rows["duplicate_key"]["typed"]["guard_and_preserved"])
        self.assertTrue(self.rows["approved"]["typed"]["guard_and_preserved"])
        self.assertTrue(self.rows["integral_float"]["typed"]["guard_and_preserved"])


if __name__=="__main__":unittest.main(verbosity=2)
