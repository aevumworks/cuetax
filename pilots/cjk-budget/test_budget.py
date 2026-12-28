import hashlib
import itertools
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from text_budget import measure


class BudgetTests(unittest.TestCase):
    def test_exact_utf8_chunk_invariance(self):
        # Independent UTF-16 code-unit oracle and all two cuts on short inputs.
        for text in ("","a","你","你好🙂x","é日本語한글𝄞", "a\r\n\0"):
            raw=text.encode("utf8")
            utf16=text.encode("utf-16-le")
            units=[int.from_bytes(utf16[i:i+2],"little") for i in range(0,len(utf16),2)]
            expected=sum(1 if x<128 else 6 for x in units)
            for a,b in itertools.combinations_with_replacement(range(len(raw)+1),2):
                r=measure([raw[:a],raw[a:b],raw[b:]])
                self.assertEqual(r["weighted_quarters"],expected)
                self.assertEqual(r["sha256"],hashlib.sha256(raw).hexdigest())
        for invalid in (b"\x80",b"\xf0\x9f",b"\xed\xa0\x80"):
            with self.assertRaises(UnicodeError):measure([invalid])

    def test_cli_no_chunk_dependent_budget(self):
        raw=("你"*100001+"🙂").encode()
        pin=hashlib.sha256(raw).hexdigest()
        with TemporaryDirectory() as d:
            p=Path(d)/"输入 text";p.write_bytes(raw)
            for n,code,limit,key in ((4096,1,150000,pin),(65536,0,150005,pin),(65536,2,150005,"0"*64)):
                r=subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("text_budget.py")),str(p),
                                  "--require-source-sha256",key,"--limit",str(limit),"--chunk-size",str(n)],capture_output=True)
                self.assertEqual(r.returncode,code,r.stderr)
            self.assertEqual(p.read_bytes(),raw)
