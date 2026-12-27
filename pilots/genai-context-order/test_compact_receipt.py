import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from compact_receipt import capture, turn_digest, verify
from context_receipt import decode, review

ROOT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def raw(obj):
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


class CompactTests(unittest.TestCase):
    def test_structural_equivalence(self):
        contract = b'{"contents":[{"role":"user","parts":[{"text":"abc","x":-0}]}],"append":[{"role":"model","parts":[{"text":"result"}]}]}'
        manifest = capture(contract, digest(contract))
        a = b'{"contents":[{"parts":[{"x":-0,"text":"abc"}],"role":"user"}]}'
        b = b'{"contents":[{"role":"user","parts":[{"text":"abc","x":-0}]},{"role":"model","parts":[{"text":"result"}]}]}'
        for x, y in [(a, b), (a, b.replace(b'-0', b'0')), (a, b.replace(b'-0', b'"-0"')),
                     (a, b.replace(b'"abc"', b'"changed"')),
                     (a, b'{"contents":[{"role":"user","parts":[{"text":"abc","x":-0}]}]}')]:
            self.assertEqual(verify(manifest, decode(x), decode(y)),
                             review(decode(contract), decode(x), decode(y)))
        self.assertTrue(verify(manifest, decode(a), decode(b))["matched"])
        self.assertNotEqual(turn_digest(decode(b'["number","1"]')), turn_digest(decode(b'1')))
        self.assertNotEqual(turn_digest(decode(b'{"x":true}')), turn_digest(decode(b'{"x":1}')))
        self.assertEqual(turn_digest(decode(br'{"a":"\u0061","b":1}')),
                         turn_digest(decode(b'{"b":1,"a":"a"}')))

    def test_invalid_manifest(self):
        contract = raw({"contents": [{"role": "user", "parts": [{"text": "a"}]}],
                        "append": [{"role": "model", "parts": [{"text": "b"}]}]})
        m = capture(contract, digest(contract))
        with self.assertRaises(ValueError):
            capture(contract, "0"*64)
        for candidate in [{**m, "schema": "unknown"}, {**m, "contents_sha256": []},
                          {**m, "append_sha256": ["not a digest"]}, {**m, "approved_sha256": 1},
                          {**m, "contents_sha256": ["a"*64]*512}]:
            with self.assertRaises(ValueError):
                verify(candidate, {}, {})

    def test_cli_without_original_and_read_only(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            a, m, f, c = map(p.__truediv__, ["approved.json", "manifest.json", "first.json", "next.json"])
            long_text = "independently approved fictional multilingual content 图😀" * 1000
            base = [{"role": "user", "parts": [{"text": long_text}]}]
            append = [{"role": "model", "parts": [{"text": "only a fictional result"}]}]
            approval = raw({"contents": base, "append": append})
            a.write_bytes(approval)
            f.write_bytes(raw({"contents": base}))
            c.write_bytes(raw({"contents": base + append}))
            def cli(mode, args, expected):
                r = subprocess.run([sys.executable, "-S", "-B", str(ROOT / "compact_receipt.py"),
                                    mode, *map(str, args)], capture_output=True, timeout=10)
                self.assertEqual(r.returncode, expected, r.stderr)
                return r
            created = cli("capture", [a, "--require-approved-sha256", digest(approval),
                                      "--out", m], 0)
            manifest = m.read_bytes()
            pin = digest(manifest)
            self.assertEqual(json.loads(created.stdout)["contract_sha256"], pin)
            self.assertNotIn(b"independently approved fictional", manifest)
            self.assertLess(len(manifest), len(approval))
            cli("capture", [a, "--require-approved-sha256", digest(approval), "--out", m], 2)
            a.rename(p / "archived-original.json")
            self.assertFalse(a.exists())
            result = cli("verify", [m, f, c, "--require-contract-sha256", pin], 0)
            self.assertTrue(json.loads(result.stdout)["matched"])
            c.write_bytes(raw({"contents": append + base}))
            result = cli("verify", [m, f, c, "--require-contract-sha256", pin], 1)
            self.assertEqual(json.loads(result.stdout)["continuation"]["first_differing_turn"], 0)
            cli("verify", [m, f, c, "--require-contract-sha256", "0"*64], 2)
            self.assertEqual(m.read_bytes(), manifest)
            self.assertEqual((p / "archived-original.json").read_bytes(), approval)


if __name__ == "__main__":
    unittest.main()
