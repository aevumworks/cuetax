import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from chain_receipt import capture, verify

ROOT=Path(__file__).resolve().parent


def raw(value):
    return json.dumps(value,ensure_ascii=False).encode("utf8")


def pin(value):
    return hashlib.sha256(value).hexdigest()


def turn(text,role="user"):
    return {"role":role,"parts":[{"text":text}]}


APPROVED={"steps":[{"id":"initial","append":[turn("long context")]},
                   {"id":"r1","append":[turn("tool response","model")]},
                   {"id":"r2","append":[turn("second response")]}]}
ORIGINAL=raw(APPROVED)
MANIFEST=capture(ORIGINAL,pin(ORIGINAL))
expected=[]
REQUESTS={}
for step in APPROVED["steps"]:
    expected+=step["append"]
    REQUESTS[step["id"]]={"contents":list(expected)}


class ChainTests(unittest.TestCase):
    def test_first_bad_step_and_missing(self):
        r=verify(MANIFEST,{"requests":REQUESTS})
        self.assertTrue(r["matched"])
        late={**REQUESTS,"r2":{"contents":list(reversed(REQUESTS["r2"]["contents"]))}}
        self.assertEqual(verify(MANIFEST,{"requests":late})["first_nonmatching_step"],"r2")
        mixed={k:v for k,v in late.items() if k!="r1"}
        r=verify(MANIFEST,{"requests":mixed})
        self.assertEqual(r["status"],"unverified")
        self.assertEqual(r["first_nonmatching_step"],"r1")
        self.assertEqual(r["step_ids_by_status"],{"unverified":["r1"],"differs":["r2"],"matches":["initial"]})
        r=verify(MANIFEST,{"requests":{**REQUESTS,"r1":{}}})
        self.assertEqual(r["step_ids_by_status"]["unverified"],["r1"])
        self.assertEqual(r["step_ids_by_status"]["matches"],["initial","r2"])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):capture(ORIGINAL,"0"*64)
        for value in [
            {"steps":[]},
            {"steps":[APPROVED["steps"][0],APPROVED["steps"][0]]},
            {"steps":[{"id":"../bad","append":[turn("x")]}]},
            {"steps":[{"id":"x","append":[turn("x")]*513}]},
        ]:
            encoded=raw(value)
            with self.assertRaises(ValueError):capture(encoded,pin(encoded))
        for value in [{"requests":{**REQUESTS,"extra":{}}},{"requests":[]}]:
            with self.assertRaises(ValueError):verify(MANIFEST,value)
        for bad in [{**MANIFEST,"schema":"wrong"},
                    {**MANIFEST,"steps":[{"id":"x","append_sha256":["not hex"]}]}]:
            with self.assertRaises(ValueError):verify(bad,{"requests":REQUESTS})

    def test_cli_original_removed_and_mixed_verdict(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            approved,manifest,observed=[root/name for name in ("approved.json","chain.json","requests.json")]
            approved.write_bytes(ORIGINAL)
            observed.write_bytes(raw({"requests":REQUESTS}))
            def cli(mode,args,code):
                proc=subprocess.run([sys.executable,"-S","-B",str(ROOT/"chain_receipt.py"),
                                     mode,*map(str,args)],capture_output=True,timeout=10)
                self.assertEqual(proc.returncode,code,proc.stderr)
                return json.loads(proc.stdout) if proc.stdout else None
            created=cli("capture",[approved,"--require-approved-sha256",pin(ORIGINAL),"--out",manifest],0)
            manifest_bytes=manifest.read_bytes()
            self.assertEqual(created["contract_sha256"],pin(manifest_bytes))
            self.assertNotIn(b"long context",manifest_bytes)
            cli("capture",[approved,"--require-approved-sha256",pin(ORIGINAL),"--out",manifest],2)
            approved.rename(root/"archive.json")
            args=[manifest,observed,"--require-contract-sha256",pin(manifest_bytes)]
            self.assertTrue(cli("verify",args,0)["matched"])
            observed.write_bytes(raw({"requests":{**REQUESTS,"r2":REQUESTS["initial"]}}))
            self.assertEqual(cli("verify",args,1)["first_nonmatching_step"],"r2")
            observed.write_bytes(raw({"requests":{"initial":REQUESTS["initial"],"r2":REQUESTS["initial"]}}))
            result=cli("verify",args,2)
            self.assertEqual(result["step_ids_by_status"]["differs"],["r2"])
            self.assertEqual(result["step_ids_by_status"]["unverified"],["r1"])
            self.assertEqual(manifest.read_bytes(),manifest_bytes)
            self.assertEqual((root/"archive.json").read_bytes(),ORIGINAL)


if __name__=="__main__":
    unittest.main()
