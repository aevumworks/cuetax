"""Native CPython stale source-backed bytecode versus an independently approved test."""
import hashlib
import json
import os
from pathlib import Path
import py_compile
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
    return {k:v for k,v in os.environ.items() if k.upper() not in {"PYTHONOPTIMIZE","PYTHONPYCACHEPREFIX"}}


class PilotBytecodeTests(unittest.TestCase):
    def test_native_stale_bytecode_green_against_approved_source(self):
        for mode in (py_compile.PycInvalidationMode.TIMESTAMP,py_compile.PycInvalidationMode.UNCHECKED_HASH):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);folder=root/"pilots"/"fixture";folder.mkdir(parents=True)
                source=folder/"test_fixture.py"
                good="import unittest\nclass Checks(unittest.TestCase):\n    def test_required(self): self.assertEqual(17, 17)\n"
                bad=good.replace("(17, 17)","(71, 17)")
                source.write_text(good,encoding="utf8")
                stamp=1_700_000_000_000_000_000
                os.utime(source,ns=(stamp,stamp))
                # For a deterministic ordinary timestamp cache, the two
                # edits have equal size and identical timestamp.
                pyc=folder/"__pycache__"/f"test_fixture.{sys.implementation.cache_tag}.pyc"
                pyc.parent.mkdir()
                py_compile.compile(str(source),cfile=str(pyc),doraise=True,invalidation_mode=mode)
                cache_bytes=pyc.read_bytes()
                source.write_text(bad,encoding="utf8")
                os.utime(source,ns=(stamp,stamp))
                approved=root/"pilot-test-source.json"
                approved.write_text(json.dumps({"scope":SCOPE,"files":list(inventory(root).values())}),encoding="utf8")
                pin=hashlib.sha256(approved.read_bytes()).hexdigest()
                required=["test_fixture.Checks.test_required"]
                env=clean_env()
                ordinary=subprocess.run([sys.executable,"-B","-m","unittest","-v"],cwd=folder,env=env,
                                        capture_output=True,text=True,timeout=20)
                self.assertEqual(ordinary.returncode,0,ordinary.stderr)
                self.assertIn("test_required",ordinary.stderr)
                self.assertTrue(review(root,approved,pin)["matched"])
                direct=subprocess.run([sys.executable,"-B","-c",RUNNER],cwd=folder,env=env,
                                      capture_output=True,text=True,timeout=20)
                raw=json.loads(next(s[len(REPORT_PREFIX):] for s in direct.stdout.splitlines() if s.startswith(REPORT_PREFIX)))
                self.assertEqual(direct.returncode,0)
                self.assertTrue(qualify(raw,required)["matched"])
                self.assertFalse(qualify(raw,required,require_fresh_cache=True)["matched"])
                self.assertFalse(raw["fresh_cache"])
                with tempfile.TemporaryDirectory() as fresh:
                    isolated=subprocess.run([sys.executable,"-B","-X",f"pycache_prefix={fresh}","-c",RUNNER,fresh],
                                            cwd=folder,env=env,capture_output=True,text=True,timeout=20)
                    raw=json.loads(next(s[len(REPORT_PREFIX):] for s in isolated.stdout.splitlines() if s.startswith(REPORT_PREFIX)))
                    self.assertEqual(isolated.returncode,1,isolated.stderr)
                    self.assertTrue(raw["fresh_cache"])
                    self.assertFalse(qualify(raw,required,require_fresh_cache=True)["matched"])
                    self.assertFalse(list(Path(fresh).iterdir()))
                for name in ("verify_pilots.py","pilot_source_receipt.py"):
                    shutil.copyfile(ROOT/name,root/name)
                roster=root/"pilot-test-roster.json"
                roster.write_text(json.dumps({"pilots/fixture":required}),encoding="utf8")
                r=subprocess.run([sys.executable,"-B",str(root/"verify_pilots.py"),
                                  "--require-source-manifest-sha256",pin],cwd=root,
                                 env=env,capture_output=True,text=True,timeout=30)
                self.assertEqual(r.returncode,1,r.stderr)
                report=json.loads(r.stdout[r.stdout.find("{\n  \"pilots\":"):])
                self.assertTrue(report["test_sources"]["matched"])
                self.assertFalse(report["matched"])
                self.assertTrue(report["pilots"][0]["fresh_cache"])
                self.assertEqual(pyc.read_bytes(),cache_bytes)
                self.assertTrue(review(root,approved,pin)["matched"])

    def test_nonempty_or_mismatched_cache_is_refused_before_discovery(self):
        with tempfile.TemporaryDirectory() as tmp,tempfile.TemporaryDirectory() as cache:
            folder=Path(tmp)
            (folder/"test_fixture.py").write_text('from pathlib import Path\nPath("imported").touch()\n',encoding="utf8")
            (Path(cache)/"marker").touch()
            env=clean_env()
            r=subprocess.run([sys.executable,"-B","-X",f"pycache_prefix={cache}","-c",RUNNER,cache],
                             cwd=folder,env=env,capture_output=True,text=True,timeout=20)
            self.assertEqual(r.returncode,2,r.stderr)
            self.assertFalse((folder/"imported").exists())
            summary=json.loads(next(s[len(REPORT_PREFIX):] for s in r.stdout.splitlines() if s.startswith(REPORT_PREFIX)))
            self.assertEqual(summary["tests"],0)
            self.assertFalse(summary["fresh_cache"])
            with tempfile.TemporaryDirectory() as other:
                r=subprocess.run([sys.executable,"-B","-X",f"pycache_prefix={other}","-c",RUNNER,cache],
                                 cwd=folder,env=env,capture_output=True,text=True,timeout=20)
                self.assertEqual(r.returncode,2,r.stderr)
                self.assertFalse((folder/"imported").exists())
