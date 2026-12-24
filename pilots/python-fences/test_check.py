import ast
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
import tempfile
import unittest

spec = spec_from_file_location("python_fence_check",Path(__file__).with_name("check.py"))
mod = module_from_spec(spec)
spec.loader.exec_module(mod)
check = mod.check


def markdown(*items):
    return "\n".join(" ```python\n"+text+"\n ```\n" for text in items)


class PythonFenceTests(unittest.TestCase):
    def test_ast_can_accept_top_level_await_that_script_compilation_rejects(self):
        code = "await harmless()"
        self.assertIsInstance(ast.parse(code),ast.Module)
        result, status = check(markdown(code),1)
        self.assertEqual(status,1)
        self.assertTrue(result["blocks"][0]["top_level_await_context_possible"])
        self.assertEqual(check(markdown(code),1,[1])[1],0)

    def test_only_explicit_cell_block_gets_await_permission(self):
        text = markdown("async with example():\n    pass","await example()",
                        "async def f():\n    await example()")
        result, status = check(text,3,[1])
        self.assertEqual(status,1)
        self.assertEqual([b["status"] for b in result["blocks"]],
                         ["pass","syntax_rejected","pass"])

    def test_cell_mode_is_not_a_syntax_bypass(self):
        for mode in ([],[1]):
            result,status=check(markdown("return 1"),1,mode)
            self.assertEqual(status,1)

    def test_explicit_coverage_and_ordinals(self):
        self.assertEqual(check(markdown("x = 1"),2)[1],2)
        for ordinals in ([0],[2],[1,1],[True]):
            with self.assertRaises(ValueError):
                check(markdown("x = 1"),1,ordinals)

    def test_compilation_never_runs_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/"must-not-exist"
            result,status=check(markdown(f"open({str(file)!r}, 'w').write('hello')"),1)
            self.assertEqual(status,0)
            self.assertFalse(file.exists())
