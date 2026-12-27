import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from verify_pilots import RUNNER,REPORT_PREFIX,qualify,load_roster


class PilotRosterTests(unittest.TestCase):
    def run_fixture(self,source):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test_fixture.py"
            path.write_text("import unittest\n"+source,encoding="utf8")
            proc=subprocess.run([sys.executable,"-B","-c",RUNNER],cwd=tmp,
                                capture_output=True,text=True,timeout=20)
            lines=[s[len(REPORT_PREFIX):] for s in proc.stdout.splitlines() if s.startswith(REPORT_PREFIX)]
            self.assertEqual(len(lines),1,proc.stderr)
            return proc.returncode,json.loads(lines[0])

    def test_native_same_count_replacement_and_repetition(self):
        baseline="class Checks(unittest.TestCase):\n    def test_required(self): pass\n    def test_control(self): pass\n"
        expected=["test_fixture.Checks.test_required","test_fixture.Checks.test_control"]
        replacement=baseline.replace("test_required","test_unrelated")
        duplicate=baseline+"""def load_tests(loader,tests,pattern):
    return unittest.TestSuite([Checks("test_control"),Checks("test_control")])
"""
        for code,accepted in [(baseline,True),(replacement,False),(duplicate,False)]:
            status,r=self.run_fixture(code)
            self.assertEqual((status,r["tests"],r["successful"]),(0,2,True))
            self.assertEqual(qualify(r,expected,require_no_skips=True)["matched"],accepted)

    def test_native_expected_failure_is_green_but_not_passed(self):
        required=["test_fixture.Checks.test_required"]
        source="""class Checks(unittest.TestCase):
    @unittest.expectedFailure
    def test_required(self): self.fail("fictional")
"""
        code,r=self.run_fixture(source)
        self.assertEqual((code,r["tests"],r["successful"],r["skipped"]),(0,1,True,0))
        q=qualify(r,required,require_no_skips=True)
        self.assertFalse(q["matched"])
        self.assertEqual(q["bad_test_events"][0]["events"],{"started":1,"expected_failure":1})
        skip="""class Checks(unittest.TestCase):
    @unittest.skip("fictional optional runtime")
    def test_required(self): pass
"""
        code,r=self.run_fixture(skip)
        self.assertEqual(code,0)
        self.assertTrue(qualify(r,required)["matched"])
        self.assertFalse(qualify(r,required,require_no_skips=True)["matched"])

    def test_literal_roster_hash_and_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"approved.json";raw=b'{"pilots/a":["test_fixture.Checks.test_required"]}'
            p.write_bytes(raw)
            digest=hashlib.sha256(raw).hexdigest()
            roster,actual=load_roster(p,digest)
            self.assertEqual(actual,digest)
            self.assertEqual(list(roster),["pilots/a"])
            with self.assertRaises(ValueError):load_roster(p,"0"*64)
            for bad in (b'{}',b'{"pilots/a":["x","x"]}',b'{"pilots/a":["x"],"pilots/a":["y"]}'):
                p.write_bytes(bad)
                with self.assertRaises(ValueError):load_roster(p)
