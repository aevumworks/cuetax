import copy,unittest
from notebook_receipt import current,review
class NotebookTests(unittest.TestCase):
    def setUp(self):
        self.nb={"nbformat":4,"cells":[{"cell_type":"code","id":n,"source":s,"outputs":[{"text":o}]} for n,s,o in [("a","rate=2",""),("b","print(rate*3)","6"),("c","print(rate%2)","0"),("d","print('hi')","hi")]]}
        self.plan={"context_sha256":"a"*64,"cells":[{"id":n,"depends_on":deps} for n,deps in [("a",[]),("b",["a"]),("c",["a"]),("d",[])]]}
        self.receipt=current(self.nb,self.plan)
    def result(self): return [c["status"] for c in review(self.nb,self.plan,self.receipt)["cells"]]
    def test_dependency_change(self):
        self.nb["cells"][0]["source"]="rate=4"
        self.assertEqual(self.result(),["input_changed"]*3+["match"])
    def test_output_and_missing(self):
        self.nb["cells"][1]["outputs"]=[{"text":"7"}]
        self.receipt.pop("c")
        self.assertEqual(self.result(),["match","output_changed","missing","match"])
    def test_context(self):
        self.plan["context_sha256"]="b"*64
        self.assertEqual(self.result(),["input_changed"]*4)
    def test_malformed_rosters(self):
        for variant in ("order","duplicate","future","extra"):
            with self.subTest(variant=variant):
                n,p,r=copy.deepcopy((self.nb,self.plan,self.receipt))
                if variant=="order": n["cells"].reverse()
                if variant=="duplicate": n["cells"][1]["id"]="a"
                if variant=="future": p["cells"][0]["depends_on"]=["b"]
                if variant=="extra": r["phantom"]=r["a"]
                with self.assertRaises(ValueError): review(n,p,r)
    def test_source_list_matches_string(self):
        self.nb["cells"][0]["source"]=["rate","=2"]
        self.assertTrue(review(self.nb,self.plan,self.receipt)["matches"])
    def test_upstream_unverified(self):
        self.receipt.pop("a")
        self.assertEqual(self.result(),["missing","upstream_unverified","upstream_unverified","match"])
        self.receipt=current(self.nb,self.plan)
        self.nb["cells"][0]["outputs"]=[{"text":"different"}]
        self.assertEqual(self.result(),["output_changed","upstream_unverified","upstream_unverified","match"])
    def test_no_vacuous_success_or_invalid_cell(self):
        with self.assertRaises(ValueError): current({"nbformat":4,"cells":[]},{"context_sha256":"a"*64,"cells":[]})
        self.nb["cells"].append({"cell_type":"mystery"})
        with self.assertRaises(ValueError): current(self.nb,self.plan)
