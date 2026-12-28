import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from review import SCHEMA,hash_bytes,review


def raw(outputs):return json.dumps({"schema":SCHEMA,"outputs":outputs},sort_keys=True).encode()


class Tests(unittest.TestCase):
    def test_owner_content_and_invalid_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            owners=[{"session":"A","generation":0,"call":"c1"},{"session":"A","generation":1,"call":"c1"}]
            bodies=[b"old",b"new"]
            approved=raw([dict(x,bytes=len(b),sha256=hash_bytes(b)) for x,b in zip(owners,bodies)])
            pin=hash_bytes(approved)
            (root/"old.txt").write_bytes(bodies[0]);(root/"new.txt").write_bytes(bodies[1])
            for paths,reasons in ((["old.txt","new.txt"],[]),(["new.txt","new.txt"],["changed_content"]),
                (["new.txt","old.txt"],["changed_content","changed_content"]),(["notfound.txt","new.txt"],["missing_file"]),
                (["../old.txt","new.txt"],["unavailable_reference"]),(["CON.txt","new.txt"],["unavailable_reference"])):
                observed=raw([dict(x,path=p) for x,p in zip(owners,paths)])
                r=review(root,approved,observed,pin);self.assertEqual([v["reason"] for v in r["rejected"]],reasons)
                self.assertEqual(r["matched"],not reasons)
            if sys.platform!="win32":
                (root/"link.txt").symlink_to(root/"old.txt")
                self.assertEqual(review(root,approved,raw([dict(owners[0],path="link.txt"),dict(owners[1],path="new.txt")]),pin)["rejected"][0]["reason"],"unavailable_reference")
            a=root/"a.json";a.write_bytes(approved);b=root/"b.json"
            for entries,code in (([dict(owners[0],path="old.txt"),dict(owners[1],path="new.txt")],0),
                                 ([dict(owners[0],path="new.txt")],1),
                                 ([dict(owners[0],path="old.txt"),dict(owners[0],path="new.txt")],2)):
                b.write_bytes(raw(entries))
                r=subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("review.py")),str(root),str(a),str(b),"--require-approved-sha256",pin],capture_output=True)
                self.assertEqual(r.returncode,code,r.stderr)
            self.assertEqual((root/"old.txt").read_bytes(),b"old")
            self.assertEqual((root/"new.txt").read_bytes(),b"new")
            # Repeated overwrite of the very same path: the retained original
            # digest must be rejected as changed content, not an unreadable file.
            (root/"old.txt").write_bytes(b"new")
            r=review(root,approved,raw([dict(owners[0],path="old.txt"),dict(owners[1],path="new.txt")]),pin)
            self.assertEqual(r["rejected"],[{"approved_ordinal":0,"reason":"changed_content"}])
