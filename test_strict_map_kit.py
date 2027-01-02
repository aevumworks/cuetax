import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from build_strict_map_kit import build
D=Path(__file__).with_name("strict-map-demo")
PINS={'strict-map.pyz': 'f1e8d283a3c995b27fc249b4f0af858ae1589aae7b9f2158dca4ed0a7423912a', 'duplicate.json': '6636ee685ec8c9ab4cd49fde95ed83981507944ac307ca2c26ce4f33538b584e', 'changed.json': '6902ade66cb9928fc3f81afc77f8993393fde4a161277b64fe7a4d44e18ab6be', 'matching.json': 'fb943fff8ea7bcb60fef166fc0222d8864f6c7f2165a57e20591dea813ab729e', 'approved.json': '7432f7b83ea32acf171ee847cccf907b9a105df7fd867f5e51250186a36bccfd', 'schema.json': 'c000a9a86955e10d4396bbd992bbbb29f59dc464d3d69645c3bf019edcf34a0f'}
class StrictMapKit(unittest.TestCase):
    def test_detached_zipapp(self):
        for name,digest in PINS.items():self.assertEqual(hashlib.sha256((D/name).read_bytes()).hexdigest(),digest)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);app=d/"app.pyz";build(app)
            self.assertEqual(app.read_bytes(),(D/"strict-map.pyz").read_bytes())
            for op,file,other,expected in [
                ("inspect","schema.json",None,0),("encode","approved.json",None,0),
                ("decode","matching.json",None,0),("check","approved.json","matching.json",0),
                ("check","approved.json","changed.json",1),("check","approved.json","duplicate.json",2)]:
                path=d/file;path.write_bytes((D/file).read_bytes());pin=hashlib.sha256(path.read_bytes()).hexdigest()
                args=[sys.executable,"-S","-B",str(app),op,str(path)]
                if other:
                    (d/other).write_bytes((D/other).read_bytes());args.append(str(d/other))
                r=subprocess.run(args+["--sha256",pin],capture_output=True,cwd=d)
                self.assertEqual(r.returncode,expected,r.stderr)
                x=json.loads(r.stdout)
                if op=="encode":self.assertEqual(x,json.loads((D/"matching.json").read_bytes()))
                elif op=="decode":self.assertEqual(x,json.loads((D/"approved.json").read_bytes()))
                elif expected==1:self.assertEqual(x["changed"],1)
            r=subprocess.run([sys.executable,"-S","-B",str(app),"inspect",str(d/"schema.json"),"--sha256","0"*64],capture_output=True,cwd=d)
            self.assertEqual(r.returncode,2)
