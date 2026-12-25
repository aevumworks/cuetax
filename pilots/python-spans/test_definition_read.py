import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from definition_read import excerpt, load, select


class DefinitionTests(unittest.TestCase):
    def test_decorated_nested_async_and_unicode_separator(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "demo.py"
            raw = 'class Example:\n    @decorate(\n        1)\n    async def method(self):\n        def inner():\n            return "a\u2028b"\n        return inner\n'
            p.write_text(raw,encoding="utf-8")
            text, _, items = load(p)
            method = select(items,name="Example.method")
            self.assertEqual((method["start_line"],method["def_line"],method["end_line"]),(2,4,7))
            self.assertEqual(method["kind"],"async")
            self.assertEqual(excerpt(text,method),raw[raw.index("    @"):])
            inner = select(items,name="Example.method.inner")
            self.assertEqual(excerpt(text,inner),'        def inner():\n            return "a\u2028b"\n')

    def test_parenthesized_multiline_decorator_uses_lexical_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "parenthesized.py"
            raw = '@(\n    decorate\n)\ndef target():\n    pass\n'
            p.write_text(raw)
            text, _, items = load(p)
            item = select(items,name="target")
            self.assertTrue(item["verified"])
            self.assertEqual(item["start_line"],1)
            self.assertEqual(excerpt(text,item),raw)

    def test_ambiguous_names_need_exact_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ambiguous.py"
            p.write_text('if flag:\n    def foo(): pass\nelse:\n    def foo(): pass\n')
            text, _, items = load(p)
            with self.assertRaises(ValueError):
                select(items, name="foo")
            self.assertEqual(excerpt(text,select(items,name="foo",line=4)), "    def foo(): pass\n")

    def test_encoding_and_line_endings(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "latin.py"
            raw = b'# coding: latin-1\r\ndef caf\xe9():\r\n    return 2'
            p.write_bytes(raw)
            text, sha, items = load(p)
            self.assertEqual(excerpt(text,select(items,name="café")), "def café():\n    return 2")
            self.assertEqual(len(sha),64)
            self.assertEqual(p.read_bytes(),raw)

    def test_cli_never_executes_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "file.py"
            p.write_text('raise RuntimeError("not run")\ndef f():\n    return 4\n')
            script = Path(__file__).with_name("definition_read.py")
            r = subprocess.run([sys.executable,str(script),str(p),"--name","f"],text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(r.stdout)["source"],"def f():\n    return 4\n")
            for args in ([],["--name","missing"],["--list","--line","2"]):
                r = subprocess.run([sys.executable,str(script),str(p),*args],capture_output=True)
                self.assertEqual(r.returncode,2)
                self.assertEqual(r.stdout,b"")

