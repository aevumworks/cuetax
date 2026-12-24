"""Qualify explicitly selected Python Markdown fences by compilation, not execution."""
import argparse
import ast
import json
from pathlib import Path

from markdown_it import MarkdownIt


def check(text, expected_blocks, cell_blocks=()):
    blocks = [t for t in MarkdownIt("commonmark").parse(text)
              if t.type == "fence" and t.info.strip() in {"python", "py"}]
    if type(expected_blocks) is not int or expected_blocks < 1:
        raise ValueError("expected block count must be positive")
    if (any(type(i) is not int or not 1 <= i <= expected_blocks
            for i in cell_blocks) or len(set(cell_blocks)) != len(cell_blocks)):
        raise ValueError("cell block indices must be unique and in the declared range")
    if len(blocks) != expected_blocks:
        return {"expected": expected_blocks, "observed": len(blocks),
                "status": "coverage_mismatch", "blocks": []}, 2
    result = []
    for i, token in enumerate(blocks, 1):
        entry = {"block": i, "fence_line": token.map[0] + 1,
                 "mode": "cell" if i in cell_blocks else "script"}
        try:
            # Compiling to a code object checks scope restrictions that
            # ast.parse alone omits. Never evaluate the compiled object.
            flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT if i in cell_blocks else 0
            compile(token.content, "<markdown-fence>", "exec",
                    flags=flags, dont_inherit=True)
            entry["status"] = "pass"
        except SyntaxError as error:
            entry.update(status="syntax_rejected", snippet_line=error.lineno)
            if not flags:
                try:
                    compile(token.content, "<markdown-fence>", "exec",
                            flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT, dont_inherit=True)
                    entry["top_level_await_context_possible"] = True
                except SyntaxError:
                    entry["top_level_await_context_possible"] = False
        result.append(entry)
    code = int(any(r["status"] != "pass" for r in result))
    return {"expected": expected_blocks, "observed": len(blocks),
            "status": "rejected" if code else "pass", "blocks": result}, code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", type=Path)
    parser.add_argument("--expect-blocks", required=True, type=int)
    parser.add_argument("--cell-block", action="append", type=int, default=[],
                        help="one-based selected fence explicitly intended for top-level await")
    args = parser.parse_args()
    try:
        result, code = check(args.markdown.read_text(encoding="utf-8"),
                             args.expect_blocks, args.cell_block)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
