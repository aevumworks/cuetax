import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from alias_handoff_receipt import review
ROOT=Path(__file__).resolve().parent
def raw(x):return json.dumps(x,separators=(',',':')).encode()
SOURCE=raw({'requestId':10,'quantity':3})
PLAN={'source_sha256':hashlib.sha256(SOURCE).hexdigest(),'aliases':{'requestId':'jobId','quantity':'units'},'derived':{'billableUnits':6}}
def check(plan,source,observed):
    p=raw(plan);return review(p,source,observed,hashlib.sha256(p).hexdigest())

class AliasHandoff(unittest.TestCase):
    def test_independent_mapping_controls(self):
        self.assertTrue(check(PLAN,SOURCE,raw({'jobId':10,'units':3,'billableUnits':6}))['matched'])
        self.assertEqual(check(PLAN,SOURCE,raw({'jobId':3,'units':10,'billableUnits':6}))['changed_values'],2)
        self.assertEqual(check(PLAN,SOURCE,b'{"jobId":10,"units":3.0,"billableUnits":6}')['changed_values'],1)
        self.assertEqual(check(PLAN,SOURCE,raw({'jobId':10,'units':3}))['missing_fields'],1)
        for plan in ({**PLAN,'aliases':{'requestId':'units','quantity':'units'}},{**PLAN,'derived':{'units':6}},{**PLAN,'aliases':{'quantity':'units'}}):
            with self.assertRaises(ValueError):check(plan,SOURCE,b'{}')
        with self.assertRaises(ValueError):check(PLAN,SOURCE,b'{"jobId":10,"jobId":11}')
        with self.assertRaises(ValueError):check(PLAN,b'{}',b'{}')
    def test_cli_and_captured_matrix(self):
        r=json.loads((ROOT/'observed-alias-mode.json').read_text());self.assertEqual(len(r['cases']),12);self.assertEqual(sum(c['matched'] for c in r['cases']),2)
        self.assertEqual(sum(c['output_serialization_schema_valid'] and not c['matched'] for c in r['cases']),4)
        with tempfile.TemporaryDirectory(prefix='别名 review ') as td:
            p=Path(td);a=p/'plan.json';b=p/'source.json';c=p/'out.json'
            a.write_bytes(raw(PLAN));b.write_bytes(SOURCE);pin=hashlib.sha256(a.read_bytes()).hexdigest()
            args=[sys.executable,'-S','-B',str(ROOT/'alias_handoff_receipt.py'),str(a),str(b),str(c),'--require-plan-sha256',pin]
            for obj,rc in [({'jobId':10,'units':3,'billableUnits':6},0),({'jobId':10,'units':3,'billableUnits':7},1)]:
                c.write_bytes(raw(obj));x=subprocess.run(args,capture_output=True);self.assertEqual(x.returncode,rc,x.stderr);self.assertNotIn('billableUnits',x.stdout.decode())
            self.assertEqual(subprocess.run(args[:-1]+['0'*64],capture_output=True).returncode,2)
if __name__=='__main__':unittest.main()
