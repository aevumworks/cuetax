import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from audit import audit

GO=os.environ.get('CUE_GO') or shutil.which('go')
if GO:
    probe=subprocess.run([GO,'version'],capture_output=True,text=True)
    if probe.returncode or not probe.stdout.startswith('go version go'):
        GO=None


@unittest.skipUnless(GO,'requires actual Go toolchain')
class GoScopeTests(unittest.TestCase):
    def test_nested_module_and_same_module_control(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'go.mod').write_text('module example.invalid/main\n\ngo 1.20\n')
            for rel in ('examples/inside','examples/nested'):
                path=root/rel; path.mkdir(parents=True);(path/'main.go').write_text('package main\nfunc main() { panic("not executed") }\n')
            (root/'examples/nested/go.mod').write_text('module example.invalid/nested\n\ngo 1.20\n')
            original={p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()}
            r=audit(GO,root,['examples/inside','examples/nested'])['observations']
            self.assertEqual([x['classification'] for x in r],['both_resolve','directory_only_resolves'])
            self.assertEqual((r[1]['root_exit'],r[1]['directory_exit']),(1,0))
            self.assertEqual({p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()},original)
            for candidate in ('../other','examples/missing','./examples/inside'):
                with self.assertRaises(ValueError): audit(GO,root,[candidate])
