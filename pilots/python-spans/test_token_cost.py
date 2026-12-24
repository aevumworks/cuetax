import unittest
from token_cost import measure


class CostTests(unittest.TestCase):
    def test_same_definition_one_read(self):
        source = "def f(): pass\n"
        result = measure([source], len)
        self.assertEqual(result["definitions"], 1)
        self.assertEqual(result["full_file_once_per_file"], len(source))
        self.assertEqual(result["decorator_physical_spans_per_definition"], len(source))
        self.assertEqual(result["median_fraction_of_file"], 1)

    def test_nested_and_decorated_ranges_can_overlap(self):
        source = "class C:\n    @mark\n    def f(self): pass\n"
        result = measure([source], len)
        self.assertEqual(result["definitions"], 2)
        self.assertGreater(result["decorator_physical_spans_per_definition"],
                           result["full_file_once_per_file"])
        self.assertGreater(result["decorator_physical_spans_per_definition"],
                           result["naive_spans_per_definition"])
        self.assertLess(result["decorator_physical_spans_per_definition"],
                        result["full_file_per_definition"])

    def test_empty_scope_refused(self):
        with self.assertRaises(ValueError):
            measure(["# no definition"], len)


if __name__ == "__main__":
    unittest.main()
