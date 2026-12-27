"""Actual Python invocation mode and independently approved test identity."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from pilot_source_receipt import inventory,review,SCOPE
from verify_pilots import RUNNER,REPORT_PREFIX,qualify


def clean_env():
    return {k:v for k,v in os.environ.items() if k.upper()!="PYTHONOPTIMIZE"}


class PilotRuntimeTests(unittest.TestCase):
    def test_optimization_changes_same_test_bytes_and_guard_refuses_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/"pilots"/"fixture";folder.mkdir(parents=True)
            source=folder/"test_fixture.py"
            source.write_text('''import unittest
from pathlib import Path
Path("imported").write_text("fixture")
class Checks(unittest.TestCase):
    def test_required(self): assert 71 == 17
''',encoding="utf8")
            manifest=root/"approved.json"
            manifest.write_text(json.dumps({"scope":SCOPE,"files":list(inventory(root).values())}),encoding="utf8")
            pin=hashlib.sha256(manifest.read_bytes()).hexdigest()
            expected=["test_fixture.Checks.test_required"]
            env=clean_env()
            # Native unittest runs exactly the same named test and same file.
            for flags,variables,status in [([],env,1),(["-O"],env,0),([],{**env,"PYTHONOPTIMIZE":"1"},0)]:
                result=subprocess.run([sys.executable,*flags,"-B","-m","unittest","-v"],cwd=folder,env=variables,
                                      capture_output=True,text=True,timeout=20)
                self.assertEqual(result.returncode,status,result.stderr)
                self.assertIn("test_required",result.stderr)
                self.assertIn("Ran 1 test",result.stderr)
                self.assertTrue(review(root,manifest,pin)["matched"])
            for flags,variables,status,started in [([],env,1,1),(["-O"],env,2,0),
                    ([],{**env,"PYTHONOPTIMIZE":"1"},2,0),(["-E"],{**env,"PYTHONOPTIMIZE":"1"},1,1)]:
                marker=folder/"imported";marker.unlink(missing_ok=True)
                r=subprocess.run([sys.executable,*flags,"-B","-c",RUNNER],cwd=folder,env=variables,
                                 capture_output=True,text=True,timeout=20)
                self.assertEqual(r.returncode,status,r.stderr)
                summary=json.loads(next(s[len(REPORT_PREFIX):] for s in r.stdout.splitlines() if s.startswith(REPORT_PREFIX)))
                self.assertEqual(summary["tests"],started)
                self.assertEqual(marker.exists(),bool(started))
                self.assertFalse(qualify(summary,expected,require_no_skips=True)["matched"])
                self.assertEqual(summary["assertions_enabled"],status!=2)
            # Explicitly verify the aggregate invocation refuses before any import.
            for name in ("verify_pilots.py","pilot_source_receipt.py"):
                shutil.copyfile(ROOT/name,root/name)
            r=subprocess.run([sys.executable,"-O","-B",str(root/"verify_pilots.py")],cwd=root,env=env,
                             capture_output=True,text=True,timeout=20)
            self.assertEqual(r.returncode,2)
            self.assertEqual(json.loads(r.stdout)["pilots"],[])

    def test_unexpected_passing_identity_is_not_an_approved_roster(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/"pilots"/"fixture";folder.mkdir(parents=True)
            source=folder/"test_fixture.py"
            source.write_text('''import unittest, helper
class Checks(unittest.TestCase):
    def test_required(self): self.assertTrue(True)
def load_tests(loader, tests, pattern):
    return helper.expand(tests)
''',encoding="utf8")
            helper=folder/"helper.py"
            helper.write_text("def expand(tests): return tests\n",encoding="utf8")
            manifest=root/"approved.json"
            manifest.write_text(json.dumps({"scope":SCOPE,"files":list(inventory(root).values())}),encoding="utf8")
            pin=hashlib.sha256(manifest.read_bytes()).hexdigest()
            required=["test_fixture.Checks.test_required"]
            for injected in (False,True):
                if injected:
                    helper.write_text('''import unittest
class Other(unittest.TestCase):
    def test_extra(self): self.assertTrue(True)
def expand(tests):
    return unittest.TestSuite([tests,Other("test_extra")])
''',encoding="utf8")
                r=subprocess.run([sys.executable,"-B","-c",RUNNER],cwd=folder,env=clean_env(),
                                 capture_output=True,text=True,timeout=20)
                self.assertEqual(r.returncode,0,r.stderr)
                summary=json.loads(next(s[len(REPORT_PREFIX):] for s in r.stdout.splitlines() if s.startswith(REPORT_PREFIX)))
                self.assertTrue(review(root,manifest,pin)["matched"])
                result=qualify(summary,required,require_no_skips=True)
                self.assertEqual(result["matched"],not injected)
                self.assertEqual(result["unexpected_tests"],["helper.Other.test_extra"] if injected else [])
                self.assertEqual(summary["tests"],2 if injected else 1)
                self.assertFalse(qualify({**summary,"optimization":1},required)["matched"])
