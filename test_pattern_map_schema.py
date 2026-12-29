import copy
import unittest
from pattern_map_schema import close_map
P="^[a-z]+$"
class TestPatternMap(unittest.TestCase):
    def test_close(self):
        raw={"type":"object","patternProperties":{P:{"type":"integer"}},"propertyNames":{"minLength":2}}
        original=copy.deepcopy(raw);result=close_map(raw,P)
        self.assertEqual(raw,original)
        self.assertEqual(result["propertyNames"],{"minLength":2,"pattern":P})
        self.assertIs(result["additionalProperties"],False)
        self.assertEqual(close_map(result,P),result)
    def test_conflict(self):
        base={"type":"object","patternProperties":{P:{"type":"integer"}}}
        for update in ({"additionalProperties":True},{"additionalProperties":{"type":"string"}},{"properties":{}},{"propertyNames":{"pattern":"x"}},{"propertyNames":{"minLength":True}},{"propertyNames":{"minLength":4,"maxLength":2}},{"patternProperties":{P:{"type":[]}}}):
            with self.assertRaises(ValueError):close_map({**base,**update},P)
        with self.assertRaises(ValueError):close_map(base,".*")
