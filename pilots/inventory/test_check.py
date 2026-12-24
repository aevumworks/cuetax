from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
spec=spec_from_file_location("inventory_check",Path(__file__).with_name("check.py"))
mod=module_from_spec(spec)
spec.loader.exec_module(mod)
inventory,read_selected=mod.inventory,mod.read_selected


class InventoryTests(unittest.TestCase):
    def test_duplicate_inline_contents_across_distinct_files_only(self):
        s=b"Keep the generated artifact in sync with the source."
        r=inventory({"a.md":s+b"\n\n"+s+b"\n","b.md":s+b"\n"})
        self.assertEqual(r["cross_file_duplicate_groups"],1)
        self.assertEqual(r["repeated_inline_occurrence_bytes"],2*len(s))
        self.assertNotIn(s.decode(),repr(r))
        self.assertEqual(inventory({"a.md":s+b"\n\n"+s})["cross_file_duplicate_groups"],0)

    def test_fences_headings_and_small_paragraphs_excluded(self):
        f=b"# Heading words\n\n```python\nprint('an example')\n```\n\nShort.\n"
        self.assertEqual(inventory({"a.md":f,"b.md":f})["cross_file_duplicate_groups"],0)

    def test_scope_rejects_duplicates_traversal_and_undeclared_files(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/"a.md").write_text("one")
            (p/"b.md").write_text("two")
            self.assertEqual(read_selected(p,["a.md"]),{"a.md":b"one"})
            for scope in (["a.md","a.md"],["../a.md"],["b.txt"],[],["missing.md"]):
                with self.assertRaises(ValueError):
                    read_selected(p,scope)
