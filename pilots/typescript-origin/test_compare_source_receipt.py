import hashlib
import json
import unittest
from compare_source_receipt import SCOPE,compare
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def make(n):
    return {"typescript":"6.0.3","source_count":n,"admitted_count":n,"external_count":0,
            "external_declaration_count":0,"external_default_library_count":0,"external_within_compiler_lib_count":0,
            "diagnostics":[],"accepted":True,"scope":SCOPE,
            "sources":[{"origin":"project","path":f"src/{i:05d}.ts","declaration":False,"source_text_sha256":hashlib.sha256(str(i).encode()).hexdigest()} for i in range(n)]}
class Receipt(unittest.TestCase):
    def test_independent_10000(self):
        a=make(10000);raw=enc(a);pin=hashlib.sha256(raw).hexdigest()
        self.assertTrue(compare(raw,enc({**a,"sources":list(reversed(a["sources"]))}),pin)["matched"])
        b=make(10000)
        for i in (11,900,9999):b["sources"][i]["source_text_sha256"]="0"*64
        r=compare(raw,enc(b),pin);self.assertFalse(r["matched"])
        self.assertEqual([x["approved_source_ordinal"] for x in r["changed_sources"]],[11,900,9999])
        b["sources"].pop(333);b["sources"].append({"origin":"project","path":"extra.ts","declaration":False,"source_text_sha256":"a"*64})
        r=compare(raw,enc(b),pin)
        self.assertEqual(r["missing_ordinals"],[333]);self.assertEqual(r["unexpected_sources"],1)
    def test_bad_receipts(self):
        a=make(2);raw=enc(a);pin=hashlib.sha256(raw).hexdigest()
        for p in ("../a","a//b","/abs","C:/foo","a\\b"):
            b=make(2);b["sources"][0]["path"]=p
            with self.assertRaises(ValueError):compare(raw,enc(b),pin)
        with self.assertRaises(ValueError):compare(raw,raw.replace(b'"accepted":true',b'"accepted":true,"accepted":true'),pin)
        with self.assertRaises(ValueError):compare(raw,raw,"0"*64)
