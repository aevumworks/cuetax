import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from context_receipt import decode, review

ROOT = Path(__file__).resolve().parent
BASE = [{"role": "user", "parts": [{"text": "first"}]},
        {"role": "model", "parts": [{"text": "middle"}]},
        {"role": "user", "parts": [{"text": "second"}]}]
APPEND = [{"role": "model", "parts": [{"functionCall": {"name": "lookup", "args": {"x": 1}}}]},
          {"role": "user", "parts": [{"functionResponse": {"name": "lookup", "response": {"ok": True}}}]}]
CONTRACT = {"contents": BASE, "append": APPEND}
FIRST = {"contents": BASE}
SECOND = {"contents": BASE + APPEND}


def raw(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def project(contract, first, second):
    return review(decode(raw(contract)), decode(raw(first)), decode(raw(second)))


class ContextTests(unittest.TestCase):
    def test_order_and_boundaries(self):
        self.assertTrue(project(CONTRACT, FIRST, SECOND)["matched"])
        reordered = {"contents": [BASE[1], {"role": "user", "parts": BASE[0]["parts"] + BASE[2]["parts"]}] + APPEND}
        r = project(CONTRACT, FIRST, reordered)
        self.assertTrue(r["first"]["matched"])
        self.assertFalse(r["continuation"]["matched"])
        self.assertEqual(r["continuation"]["first_differing_turn"], 0)
        for different in [BASE[::-1] + APPEND, BASE + APPEND[::-1], BASE + APPEND[:1], BASE + APPEND + APPEND]:
            self.assertFalse(project(CONTRACT, FIRST, {"contents": different})["matched"])
        r = project(CONTRACT, {"contents": BASE[::-1]}, SECOND)
        self.assertFalse(r["first"]["matched"])
        self.assertTrue(r["continuation"]["matched"])
        self.assertFalse(r["matched"])

    def test_json_types_and_lexical_numbers(self):
        # Object member order is immaterial. Arrays and exact numeric
        # spelling/strings remain distinct, including signed zero.
        self.assertEqual(decode(b'{"a":1,"b":true}'), decode(b'{"b":true,"a":1}'))
        for a, b in [(b'1', b'1.0'), (b'1', b'true'), (b'1', b'"1"'),
                     (b'-0', b'0'), (b'9007199254740993', b'9007199254740992'),
                     (b'1e4096', b'1e4097'), (b'[1,2]', b'[2,1]')]:
            self.assertNotEqual(decode(a), decode(b))
        first_raw = raw(FIRST)
        approved = raw(CONTRACT)
        second_raw = raw(SECOND)
        for change in [b'"x": 1.0', b'"x": true', b'"x": "1"']:
            altered = second_raw.replace(b'"x": 1', change)
            self.assertFalse(review(decode(approved), decode(first_raw), decode(altered))["matched"])

    def test_refuse_bad_json_and_scope(self):
        for invalid in [br'{"a":1,"\u0061":2}', b'NaN', br'"\ud800"', b'[' * 26 + b'0' + b']' * 26]:
            with self.assertRaises((ValueError, UnicodeError)):
                decode(invalid)
        for contract, first, second in [
            ({"contents": BASE}, FIRST, SECOND),
            (CONTRACT, {}, SECOND),
            (CONTRACT, {"contents": [{"role": "unknown", "parts": [{}]}]}, SECOND),
            (CONTRACT, {"contents": [{"role": "user", "parts": []}]}, SECOND),
            ({"contents": BASE, "append": [{}]}, FIRST, SECOND),
        ]:
            with self.assertRaises(ValueError):
                project(contract, first, second)

    def test_cli_pinned_read_only_counts(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            contract, first, second = p / "approved.json", p / "first.json", p / "next.json"
            contract.write_bytes(raw(CONTRACT))
            first.write_bytes(raw(FIRST))
            second.write_bytes(raw(SECOND))
            pin = hashlib.sha256(contract.read_bytes()).hexdigest()

            def cli(code, required=pin):
                proc = subprocess.run([sys.executable, "-S", "-B", str(ROOT / "context_receipt.py"),
                                       str(contract), str(first), str(second),
                                       "--require-contract-sha256", required],
                                      capture_output=True, timeout=10)
                self.assertEqual(proc.returncode, code, proc.stderr)
                if code < 2:
                    result = json.loads(proc.stdout)
                    self.assertEqual(result["matched"], code == 0)
                    self.assertNotIn(b'"lookup"', proc.stdout)
                    self.assertNotIn(b'"middle"', proc.stdout)
                else:
                    self.assertFalse(proc.stdout)

            cli(0)
            second.write_bytes(raw({"contents": BASE[::-1] + APPEND}))
            cli(1)
            cli(2, "0" * 64)
            self.assertEqual(contract.read_bytes(), raw(CONTRACT))
            self.assertEqual(first.read_bytes(), raw(FIRST))


if __name__ == "__main__":
    unittest.main()
