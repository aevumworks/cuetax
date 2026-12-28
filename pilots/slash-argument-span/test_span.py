import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from span_receipt import check


class SpanTests(unittest.TestCase):
    def test_exact_and_unsupported_splits(self):
        source="/review 鹈鹕\r\n  x  ".encode()
        expected="鹈鹕\r\n  x".encode()
        start=8
        end=start+len(expected)
        pin=hashlib.sha256(source).hexdigest()
        self.assertTrue(check(source,expected,pin,start,end)["accepted"])
        r=check(source,"鹈鹕 x".encode(),pin,start,end)
        self.assertFalse(r["accepted"])
        self.assertEqual(r["first_difference_byte"],6)
        with self.assertRaises(ValueError):
            check(source,b"",pin,start+1,start+1)
        with self.assertRaises(ValueError):
            check(source,b"\xff",pin,start,end)
        with self.assertRaises(ValueError):
            check(source,expected,"0"*64,start,end)
        self.assertTrue(check(source,b"",pin,end,end)["accepted"])

    def test_cli_controls(self):
        with tempfile.TemporaryDirectory() as folder:
            source,delivered=Path(folder)/"输入.txt",Path(folder)/"输出.txt"
            raw=b"/command a\t\tb"
            source.write_bytes(raw)
            delivered.write_bytes(b"a b")
            args=[sys.executable,"-S","-B",str(Path(__file__).with_name("span_receipt.py")),
                  str(source),str(delivered),"--start","9","--end",str(len(raw)),"--source-sha256"]
            pin=hashlib.sha256(raw).hexdigest()
            r=subprocess.run(args+[pin],capture_output=True)
            self.assertEqual(r.returncode,1)
            self.assertEqual(json.loads(r.stdout)["first_difference_byte"],1)
            delivered.write_bytes(b"a\t\tb")
            self.assertEqual(subprocess.run(args+[pin],capture_output=True).returncode,0)
            self.assertEqual(subprocess.run(args+["0"*64],capture_output=True).returncode,2)
            self.assertEqual(source.read_bytes(),raw)
