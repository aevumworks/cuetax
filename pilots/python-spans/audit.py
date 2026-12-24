"""Compare AST-guided source-span selection policies without execution."""
import argparse
import ast
from bisect import bisect_left
import io
import tokenize
from collections import Counter, defaultdict
import json
from pathlib import Path, PurePosixPath
import sys

DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def physical_lines(text):
    parts = text.split("\n")
    return [p + "\n" for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def exact_fragment(node, lines, start, expected):
    prefix = "if True:\n" if node.col_offset else ""
    try:
        parsed = ast.parse(prefix + "".join(lines[start - 1:node.end_lineno]))
        body = parsed.body[0].body if prefix else parsed.body
        return len(body) == 1 and ast.dump(body[0], include_attributes=False) == expected
    except (SyntaxError, IndexError, AttributeError):
        return False


def decorator_markers(text):
    """Map statement-leading @ tokens by indentation; ignore @ in expressions."""
    markers = defaultdict(list)
    first = True
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.NEWLINE:
            first = True
        elif tok.type in (tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
            continue
        else:
            if first and tok.type == tokenize.OP and tok.string == "@":
                line, column = tok.start
                markers[column].append(line)
            first = False
    return markers


def token_start(node, markers):
    if not node.decorator_list:
        return node.lineno
    candidates = markers.get(node.col_offset, [])
    end = bisect_left(candidates, node.lineno)
    count = len(node.decorator_list)
    return candidates[end-count] if end >= count else node.lineno


def audit(sources):
    counts = Counter()
    for src in sources:
        src = src.replace("\r\n", "\n").replace("\r", "\n")
        tree = ast.parse(src)
        counts["files"] += 1
        naive = src.splitlines(keepends=True)
        physical = physical_lines(src)
        markers = decorator_markers(src)
        counts["different_line_boundaries"] += naive != physical
        for node in ast.walk(tree):
            if not isinstance(node, DEFINITIONS):
                continue
            counts["definitions"] += 1
            counts["decorated"] += bool(node.decorator_list)
            start = min([node.lineno] + [d.lineno for d in node.decorator_list])
            counts["decorator_lines"] += node.lineno - start
            expected = ast.dump(node, include_attributes=False)
            for name, lines, begin in (
                ("naive", naive, node.lineno),
                ("decorators", naive, start),
                ("physical_decorators", physical, start),
                ("token_decorators", physical, token_start(node, markers)),
            ):
                matched = exact_fragment(node, lines, begin, expected)
                counts[name + ("_exact" if matched else "_not_exact")] += 1
    return dict(sorted(counts.items()))


def read_sources(root, paths):
    if not 1 <= len(paths) <= 500 or len(paths) != len(set(paths)):
        raise ValueError("provide 1–500 unique paths")
    total = 0
    for name in paths:
        rel = PurePosixPath(name)
        if (rel.is_absolute() or not rel.parts or rel.suffix != ".py"
                or name != rel.as_posix() or ".." in rel.parts or "\\" in name):
            raise ValueError("provide canonical relative Python file paths")
        path = root
        for part in rel.parts:
            path = path / part
            if path.is_symlink():
                raise ValueError("symbolic link not supported")
        if not path.is_file():
            raise ValueError("selected path is not a regular file")
        with path.open("rb") as f:
            raw = f.read(1_048_577)
        total += len(raw)
        if len(raw) > 1_048_576 or total > 8_388_608:
            raise ValueError("source byte budget exceeded")
        yield raw.decode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="stable trusted source checkout")
    parser.add_argument("file_list", type=Path, help="explicit LF-separated relative paths")
    args = parser.parse_args(argv)
    try:
        with args.file_list.open("rb") as f:
            raw = f.read(65_537)
        if len(raw) > 65_536:
            raise ValueError("file list exceeds byte budget")
        paths = raw.decode("utf-8").split("\n")
        if paths[-1] == "":
            paths.pop()
        print(json.dumps(audit(read_sources(args.root, paths)), sort_keys=True))
    except (OSError, UnicodeError, ValueError, SyntaxError, tokenize.TokenError) as exc:
        print(f"audit could not complete: {type(exc).__name__}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
