import copy,json,unittest
from pathlib import Path
from pattern_map_review import review
ROOT=Path(__file__).resolve().parent/"examples"
PIN="67783934bf815285d20b2e05dfdc1c0e2fd2fbb9d19f9d1db99a52e75426e5b6"
class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.p=(ROOT/"pattern-map-plan.json").read_bytes()
        self.c=json.loads((ROOT/"pattern-map-closed.json").read_bytes())
    def check(self,c):return review(self.p,PIN,json.dumps(c).encode())
    def test_capture(self):
        self.assertEqual(self.check(self.c)["matches"],18)
        self.assertEqual(review(self.p,PIN,(ROOT/"pattern-map-generated.json").read_bytes())["matches"],0)
    def test_diff(self):
        for modify in (lambda x:x.update(additionalProperties=0),lambda x:x.pop("propertyNames"),lambda x:x.update(type="array"),lambda x:x.update(required=[])):
            c=copy.deepcopy(self.c);modify(c["cases"][0]["result"]);self.assertEqual(self.check(c)["matches"],17)
    def test_invalid(self):
        for modify in (lambda x:x.update(plan_sha256="0"*64),lambda x:x["cases"].pop(),lambda x:x["cases"].append(x["cases"][0])):
            c=copy.deepcopy(self.c);modify(c)
            with self.assertRaises(ValueError):self.check(c)
