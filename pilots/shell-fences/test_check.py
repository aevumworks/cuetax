from pathlib import Path
import tempfile
import unittest
from check import check


class ShellFenceTests(unittest.TestCase):
    def test_real_syntax_not_prose(self):
        text = "```sh\nprintf 'ok'\n```\n\n```sh\n[benchmark](https://example.invalid)\n```\n"
        report, code = check(text, 2)
        self.assertEqual(code, 1)
        self.assertEqual([x["status"] for x in report["blocks"]], ["pass", "syntax_rejected"])

    def test_remove_block_does_not_pass_vacuously(self):
        self.assertEqual(check("```sh\necho ok\n```\n", 2)[1], 2)

    def test_markdown_literal_nested_not_shell(self):
        text = "````markdown\n```sh\nif (\n```\n````\n~~~bash\ntrue\n~~~\n"
        result, code = check(text, 1)
        self.assertEqual(code, 0)
        self.assertEqual(result["blocks"][0]["language"], "bash")

    def test_parse_does_not_execute_commands_or_guarantee_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp) / "would-be-created"
            script = f"```sh\nprintf test > '{marker}'\ncommand-not-installed-xyz\n```\n"
            self.assertEqual(check(script, 1)[1], 0)
            self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()
