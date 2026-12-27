"""Native order-sensitive registry merge and exact local composition controls."""
import hashlib,json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from jsonschema import Draft202012Validator
from referencing import Registry
from referencing.jsonschema import DRAFT202012
ROOT=Path(__file__).resolve().parent
URI="https://fixture.invalid/argument";OTHER="https://fixture.invalid/other"
def sha(x):return hashlib.sha256(x).hexdigest()
def raw(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def replay():
    a={URI:{"type":"integer"}};b={URI:{"type":"string"}}
    registry=lambda d:Registry().with_resources((u,DRAFT202012.create_resource(v)) for u,v in d.items())
    root={"type":"object","properties":{"x":{"$ref":URI}},"required":["x"]}
    native=[Draft202012Validator(root,registry=registry(a).combine(registry(b))).is_valid({"x":42}),
            Draft202012Validator(root,registry=registry(b).combine(registry(a))).is_valid({"x":42})]
    if native!=[False,True]:raise RuntimeError("native precedence changed")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);pa=p/"a";pb=p/"b";same=p/"same";extra=p/"extra";out=p/"out";out2=p/"out2"
        pa.write_bytes(raw(a));pb.write_bytes(raw(b));same.write_bytes(b'{ "https://fixture.invalid/argument" : {"type":"integer"} }')
        extra.write_bytes(b'{"https://fixture.invalid/other":{"type":"number","maximum":9007199254740993.125}}')
        def run(parts,dest,pins=None):
            args=[sys.executable,"-B",str(ROOT/"registry_compose.py")]
            pins=pins or [sha(x.read_bytes()) for x in parts]
            for path,pin in zip(parts,pins):args.extend(("--part",str(path),"--require-part-sha256",pin))
            q=subprocess.run(args+["--out",str(dest)],capture_output=True,timeout=15)
            return q.returncode,json.loads(q.stdout) if q.stdout else None
        for parts in ([pa,pb],[pb,pa]):
            code,r=run(parts,out)
            if code!=1 or r["conflict_uris"]!=[URI] or out.exists():raise RuntimeError("conflict not refused")
        code,r=run([pa,same,extra],out)
        code2,r2=run([extra,same,pa],out2)
        if code!=0 or code2!=0 or r["identical_duplicate_uris"]!=[URI] or out.read_bytes()!=out2.read_bytes():
            raise RuntimeError("composition order affected approved registry")
        if b"9007199254740993.125" not in out.read_bytes():raise RuntimeError("numeric precision lost")
        rroot=p/"root";arg=p/"args";rroot.write_bytes(raw({"type":"object","properties":{"x":{"$ref":URI},"y":{"$ref":OTHER}},"required":["x","y"]}))
        arg.write_bytes(b'{"x":42,"y":9007199254740993.125}')
        command=[sys.executable,"-B",str(ROOT/"registry_receipt.py"),str(rroot),str(out),str(arg),
                 "--require-root-sha256",sha(rroot.read_bytes()),"--require-registry-sha256",r["registry_sha256"]]
        q=subprocess.run(command,capture_output=True,timeout=15)
        if q.returncode!=0:raise RuntimeError(q.stderr)
        altered=p/"altered"
        altered.write_bytes(b'{"https://fixture.invalid/other":{"type":"number","maximum":9007199254740993.126}}')
        numeric_conflict,_=run([extra,altered],p/"numeric-conflict")
        if numeric_conflict!=1 or (p/"numeric-conflict").exists():raise RuntimeError("exact decimal conflict accepted")
        nested=p/"nested";nested.write_bytes(raw({URI:{"$ref":"https://fixture.invalid/nested"}}))
        nested_exit,_=run([nested],p/"nested-out")
        if nested_exit!=2 or (p/"nested-out").exists():raise RuntimeError("chained reference accepted")
        bad_pin,_=run([pa],p/"unused",["0"*64])
        existing,_=run([pa],out)
        if bad_pin!=2 or existing!=2:raise RuntimeError("wrong pin or overwrite accepted")
        return {"native_a_then_b_valid":native[0],"native_b_then_a_valid":native[1],
                "conflicting_orders_refused":2,"identical_duplicate_uri_count":1,"derived_bytes_order_invariant":True,
                "exact_decimal_preserved":True,"numeric_conflict_exit":numeric_conflict,"nested_reference_exit":nested_exit,"native_receiver_gate_exit":q.returncode,
                "wrong_pin_exit":bad_pin,"existing_destination_exit":existing,"network_requests":0}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
