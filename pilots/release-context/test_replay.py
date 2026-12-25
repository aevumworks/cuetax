import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from replay import verify, replay


class ReleaseContextTests(unittest.TestCase):
    def test_exact_artifact_gate_before_any_execution(self):
        with TemporaryDirectory() as td:
            p=Path(td)/'fake.whl';p.write_bytes(b'not a release')
            verify(p,hashlib.sha256(p.read_bytes()).hexdigest())
            with self.assertRaisesRegex(ValueError,'exact pinned'):
                replay(p,p)
    def test_preserved_native_observation_contract(self):
        result=json.loads(Path(__file__).with_name('observed.json').read_text())
        self.assertEqual(result['wheel_inventory'],{'batchreceipt.py':True,'fixture.py':False,'example.json':False})
        self.assertEqual(result['source_demo'],{'exit':1,'producer_exit':0,'retry_candidates':['b']})
        self.assertEqual(result['source_command_in_installed_context'],{'exit':2,'stage_created':False})
        self.assertEqual(result['installed_console_demo'],{'exit':0,'demo_ok':True})
        self.assertTrue(result['module_origin_verified_in_venv'])
