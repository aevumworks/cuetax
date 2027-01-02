import unittest
from explicit_discriminator import dispatcher
class DispatchTest(unittest.TestCase):
    def test_explicit_null_not_missing(self):
        select=dispatcher("kind",{"a":"one",None:"one","b":"two"})
        self.assertEqual(select({"kind":None}),"one")
        self.assertIsNone(select({}))
        self.assertEqual(select({"kind":"a"}),"one")
        self.assertIsNone(select({"kind":"unlisted"}))
    def test_roster(self):
        for routes in ({},{1:"one"},{"a":None}):
            with self.assertRaises(ValueError):
                dispatcher("kind",routes)
        routes={"a":"one"}
        select=dispatcher("kind",routes)
        routes["a"]="other"
        self.assertEqual(select({"kind":"a"}),"one")
