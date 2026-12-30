import unittest
from node_schema_relay_replay import replay

class NodeSchemaRelayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=replay()

    def test_native_relay_routes(self):
        d=self.result
        self.assertTrue(d["source_aware"])
        self.assertTrue(d["default_number_equality"])
        self.assertEqual(len(d["cases"]),20)
        for route in ("archived","aware","two_aware"):
            self.assertEqual(d["counts"][route],{"semantic":20,"spelling":20})
        for route in ("ordinary","aware_then_ordinary"):
            self.assertEqual(d["counts"][route],{"semantic":10,"spelling":7})
        for route in ("spread","omitted","null"):
            self.assertEqual(d["counts"][route],{"semantic":0,"spelling":0})

    def test_semantic_vs_lexical_boundaries(self):
        rows={c["token"]:c["routes"] for c in self.result["cases"]}
        for token in ("1.0","1E+000","-0"):
            self.assertTrue(rows[token]["ordinary"]["matched"])
            self.assertFalse(rows[token]["ordinary"]["spelling_matches"])
        for token in ("9007199254740993","1e-1000","1e309","18446744073709551615"):
            self.assertFalse(rows[token]["ordinary"]["matched"])
            self.assertTrue(rows[token]["aware"]["matched"])
        self.assertEqual(rows["1"]["omitted"]["state"],"omitted")
        self.assertEqual(rows["1"]["null"]["state"],"null")

    def test_archived_native_go_wire(self):
        r=self.result["actual_go"]
        self.assertEqual({k:v["matched"] for k,v in r.items()},
                         {"archived":True,"ordinary":False,"aware":True,
                          "aware_then_ordinary":False,"two_aware":True})
