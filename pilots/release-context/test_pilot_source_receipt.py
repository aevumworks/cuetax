import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from pilot_source_receipt import inventory,review,SCOPE
from verify_pilots import RUNNER,REPORT_PREFIX,qualify


class PilotSourceTests(unittest.TestCase):
    def test_native_same_id_same_count_replaced_test_body(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/"pilots"/"fixture";folder.mkdir(parents=True)
            source=folder/"test_fixture.py";manifest=root/"approved.json"
            # The original check detects an actual wrong producer. A same-ID
            # weakened body makes the wrong producer pass the identity gate.
            producer=folder/"producer.py"
            approved="import unittest, producer\nclass Checks(unittest.TestCase):\n    def test_required(self): self.assertEqual(producer.value(), 17)\n"
            modified=approved.replace("self.assertEqual(producer.value(), 17)","self.assertTrue(True)")
            source.write_text(approved,encoding="utf8")
            manifest.write_text(json.dumps({"scope":SCOPE,"files":list(inventory(root).values())}),encoding="utf8")
            pin=hashlib.sha256(manifest.read_bytes()).hexdigest()
            expected=["test_fixture.Checks.test_required"]
            for body,value,event_match,source_match in [(approved,17,True,True),(approved,71,False,True),(modified,71,True,False)]:
                source.write_text(body,encoding="utf8")
                producer.write_text(f"def value(): return {value}\n",encoding="utf8")
                r=subprocess.run([sys.executable,"-B","-c",RUNNER],cwd=folder,capture_output=True,text=True,timeout=20)
                lines=[s[len(REPORT_PREFIX):] for s in r.stdout.splitlines() if s.startswith(REPORT_PREFIX)]
                self.assertEqual(r.returncode,int(not event_match))
                self.assertEqual(len(lines),1)
                summary=json.loads(lines[0])
                self.assertEqual(qualify(summary,expected,require_no_skips=True)["matched"],event_match)
                self.assertEqual(review(root,manifest,pin)["matched"],source_match)
            self.assertEqual(review(root,manifest,pin)["changed"],["pilots/fixture/test_fixture.py"])

    def test_static_source_review_never_imports_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/"pilots"/"fixture";folder.mkdir(parents=True)
            path=folder/"test_fixture.py";path.write_bytes(b"raise RuntimeError('must not import')\n")
            manifest=root/"approved.json";manifest.write_text(json.dumps({"scope":SCOPE,"files":list(inventory(root).values())}))
            self.assertTrue(review(root,manifest)["matched"])
            extra=folder/"test_extra.py";extra.write_bytes(b"raise RuntimeError('must not import')\n")
            self.assertEqual(review(root,manifest)["unexpected"],["pilots/fixture/test_extra.py"])
            path.rename(folder/"not_a_test.py")
            self.assertEqual(review(root,manifest)["missing"],["pilots/fixture/test_fixture.py"])
            with self.assertRaises(ValueError):review(root,manifest,"0"*64)
            # Invoke the actual aggregate gate with the changed fixture.
            # It must return before any test subprocess is started.
            shutil.copyfile(ROOT/"verify_pilots.py",root/"verify_pilots.py")
            shutil.copyfile(ROOT/"pilot_source_receipt.py",root/"pilot_source_receipt.py")
            shutil.copyfile(manifest,root/"pilot-test-source.json")
            result=subprocess.run([sys.executable,"-B",str(root/"verify_pilots.py")],
                                  cwd=root,capture_output=True,timeout=20)
            self.assertEqual(result.returncode,1,result.stderr)
            report=json.loads(result.stdout)
            self.assertFalse(report["matched"])
            self.assertEqual(report["pilots"],[])
