import unittest
from token_selection import select


class SelectionTests(unittest.TestCase):
    def test_declared_weight_exact_beats_order_greedy(self):
        files={"root.md":b"abc","large.md":b"abcdef","a.md":b"x","b.md":b"y"}
        weights={"root.md":0,"large.md":5,"a.md":4,"b.md":4}
        r=select(files,weights,["root.md"],11,len)
        self.assertEqual(r["candidates"],8)
        self.assertEqual(r["optimal"]["paths"],["root.md","a.md","b.md"])
        self.assertEqual(r["optimal"]["weight"],8)
        self.assertEqual(r["order_greedy"]["weight"],5)
        self.assertEqual(r["optimal"]["tokens"],9)

    def test_never_assume_isolated_counts_are_additive(self):
        files={"a.md":b"a","b.md":b"b"}
        # Controlled, deliberately nonadditive counter, not an actual tokenizer.
        def counter(s):return {"":0,"a":3,"b":3,"a\n\nb":4}[s]
        r=select(files,{"a.md":1,"b.md":1},[],4,counter)
        self.assertEqual(r["optimal"]["paths"],["a.md","b.md"])
        self.assertEqual(r["optimal"]["tokens"],4)
        self.assertEqual(r["optimal"]["weight"],2)

    def test_required_and_invalid_selection(self):
        files={"a.md":b"aaa"}
        self.assertIsNone(select(files,{"a.md":1},["a.md"],2,len)["optimal"])
        for weights,required,budget in (({},[],3),({"a.md":True},[],3),({"a.md":1},["b.md"],3),
                                        ({"a.md":1},["a.md","a.md"],3),({"a.md":1},[],True)):
            with self.assertRaises(ValueError):select(files,weights,required,budget,len)
        with self.assertRaises(ValueError):select({"x.md":b"x"*65537},{"x.md":1},[],1,len)
