import pathlib
import tempfile
import unittest

from audit import audit, read_sources


class SpanTests(unittest.TestCase):
    def test_decorator_and_physical_lines(self):
        source = "@mark\ndef first():\n    return 'x\u2028y'\n\ndef second():\n    pass\n"
        result = audit([source])
        self.assertEqual(result["definitions"], 2)
        self.assertEqual(result["decorated"], 1)
        self.assertEqual(result["different_line_boundaries"], 1)
        self.assertEqual(result["physical_decorators_exact"], 2)
        self.assertEqual(result["decorators_not_exact"], 2)

    def test_nested_multiline_string_and_crlf(self):
        source = 'class C:\n    @staticmethod\n    def method():\n        return """x\ny"""\n'
        result = audit([source.replace("\n", "\r\n")])
        self.assertEqual(result["physical_decorators_exact"], 2)
        self.assertEqual(result["naive_not_exact"], 1)

    def test_parenthesized_decorator_is_recovered_by_token_marker(self):
        result = audit(["@(\n    mark\n)\ndef f(): pass\n"])
        self.assertEqual(result["physical_decorators_not_exact"], 1)
        self.assertEqual(result["token_decorators_exact"], 1)

    def test_nested_and_multiple_markers_do_not_use_matrix_operator(self):
        source = "class C:\n    @first\n    @(\n        a @ b\n    )\n    async def f(self): pass\n    v = (a\n         @ b)\n    @second\n    def g(self): pass\n"
        result = audit([source])
        self.assertEqual(result["definitions"], 3)
        self.assertEqual(result["token_decorators_exact"], 3)

    def test_source_is_parsed_not_executed(self):
        self.assertEqual(audit(["raise RuntimeError('not run')\ndef f(): pass\n"])["physical_decorators_exact"], 1)
        with self.assertRaises(SyntaxError):
            audit(["def invalid"])

    def test_explicit_files_and_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "a.py").write_text("def f(): pass\n")
            self.assertEqual(len(list(read_sources(root, ["a.py"]))), 1)
            for paths in ([], ["a.py", "a.py"], ["../a.py"], ["./a.py"], ["missing.py"], ["a.txt"]):
                with self.assertRaises(ValueError):
                    list(read_sources(root, paths))
            (root / "big.py").write_bytes(b"#" * 1_048_577)
            with self.assertRaises(ValueError):
                list(read_sources(root, ["big.py"]))
            (root / "link.py").symlink_to(root / "a.py")
            with self.assertRaises(ValueError):
                list(read_sources(root, ["link.py"]))


if __name__ == "__main__":
    unittest.main()
