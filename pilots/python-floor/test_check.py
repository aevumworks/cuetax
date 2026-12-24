from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from check import compare


class WheelContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def wheel(self, name, version, python, requires=''):
        path = self.root / (name + '.whl')
        with ZipFile(path, 'w') as z:
            z.writestr(f'{name}-{version}.dist-info/METADATA', f'Metadata-Version: 2.1\nName: {name}\nVersion: {version}\nRequires-Python: {python}\n{requires}\n')
        return path

    def test_declared_floor_and_selected_requirement(self):
        p = self.wheel('project', '1.0', '>=3.8', 'Requires-Dist: Dep_Name>=2.0')
        d = self.wheel('dep-name', '2.0', '>=3.9')
        self.assertEqual(compare(p,d,'3.8.20')['status'], 'selected_dependency_rejects_target')
        self.assertEqual(compare(p,d,'3.9.25')['status'], 'metadata_compatible')
        self.assertEqual(compare(p,d,'3.7.17')['status'], 'root_rejects_target')
        p = self.wheel('project', '1.0', '>=3.9', 'Requires-Dist: dep-name>=2.0')
        self.assertEqual(compare(p,d,'3.8.20')['status'], 'root_rejects_target')

    def test_reject_unrelated_conditional_or_wrong_version(self):
        d = self.wheel('dep-name', '1.0', '>=3.9')
        for requirement in ('other', 'dep-name>=2.0', 'dep-name; python_version >= "3.9"', 'dep-name[extra]'):
            p = self.wheel('project', '1.0', '>=3.8', f'Requires-Dist: {requirement}')
            with self.subTest(requirement=requirement), self.assertRaises(ValueError):
                compare(p,d,'3.8.20')


if __name__ == '__main__':
    unittest.main()
