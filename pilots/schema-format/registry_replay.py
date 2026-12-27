"""Actual jsonschema registry controls; fictional URI never fetched."""
import hashlib,json,subprocess,sys
from tempfile import TemporaryDirectory
from pathlib import Path
from jsonschema import Draft202012Validator
from referencing import Registry
from referencing.jsonschema import DRAFT202012
ROOT=Path(__file__).resolve().parent
URI="https://fixture.invalid/argument"
def raw(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def replay():
    root={"type":"object","properties":{"x":{"$ref":URI}},"required":["x"],"additionalProperties":False}
    a={URI:{"type":"integer"}};b={URI:{"type":"string"}}
    args={"x":42}
    def accept(d):return Draft202012Validator(root,registry=Registry().with_resources(
        (u,DRAFT202012.create_resource(v)) for u,v in d.items())).is_valid(args)
    if not accept(a) or accept(b):raise RuntimeError("native registry result changed")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);r=p/"root";g=p/"registry";v=p/"args";r.write_bytes(raw(root));v.write_bytes(raw(args))
        def run(d,pin):
            g.write_bytes(raw(d))
            q=subprocess.run([sys.executable,"-B",str(ROOT/"registry_receipt.py"),str(r),str(g),str(v),
                          "--require-root-sha256",sha(r.read_bytes()),"--require-registry-sha256",pin],capture_output=True,timeout=15)
            return q.returncode
        cases={"approved":run(a,sha(raw(a))),"changed_wrong_pin":run(b,sha(raw(a))),
               "changed_independently_pinned":run(b,sha(raw(b))),"missing":run({},sha(raw({}))),
               "nested_ref":run({URI:{"$ref":"https://fixture.invalid/other"}},sha(raw({URI:{"$ref":"https://fixture.invalid/other"}})))}
        if cases!={"approved":0,"changed_wrong_pin":2,"changed_independently_pinned":1,"missing":2,"nested_ref":2}:
            raise RuntimeError(cases)
        return {"identical_root_sha256":sha(raw(root)),"native_approved_valid":True,
                "native_replaced_valid":False,"cli_exits":cases,"network_requests":0}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
