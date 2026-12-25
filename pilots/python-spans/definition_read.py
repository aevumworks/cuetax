"""Read one complete Python definition without executing the module."""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import tokenize
from audit import decorator_markers, exact_fragment, physical_lines, token_start

MAX_BYTES = 1024 * 1024
MAX_DEFS = 5000


class DefinitionIndex(ast.NodeVisitor):
    def __init__(self, text):
        self.lines = physical_lines(text)
        self.markers = decorator_markers(text)
        self.scope = []
        self.items = []

    def within(self, node):
        self.scope.append(node.name)
        try:
            self.generic_visit(node)
        finally:
            self.scope.pop()

    def visit_ClassDef(self, node):
        self.within(node)

    def visit_FunctionDef(self, node):
        start = token_start(node, self.markers)
        self.items.append({
            "name": ".".join([*self.scope, node.name]),
            "kind": "async" if isinstance(node, ast.AsyncFunctionDef) else "function",
            "def_line": node.lineno,
            "start_line": start,
            "verified": exact_fragment(node, self.lines, start, ast.dump(node, include_attributes=False)),
            "end_line": node.end_lineno,
        })
        if len(self.items) > MAX_DEFS:
            raise ValueError("definition budget exceeded")
        self.within(node)

    visit_AsyncFunctionDef = visit_FunctionDef


def load(path):
    if not path.is_file() or path.suffix.lower() != ".py":
        raise ValueError("expected a local Python file")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("source exceeds byte budget")
    encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
    text = raw.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")
    index = DefinitionIndex(text)
    index.visit(ast.parse(text))
    return text, hashlib.sha256(raw).hexdigest(), sorted(index.items, key=lambda x:x["def_line"])


def select(items, *, name=None, line=None):
    found = [item for item in items if (name is None or item["name"] == name)
             and (line is None or item["def_line"] == line)]
    if len(found) != 1:
        raise ValueError("definition missing or ambiguous; provide exact definition line")
    if not found[0]['verified']:
        raise ValueError('definition span could not be verified')
    return found[0]


def excerpt(text, item):
    # AST line positions count physical LF-delimited lines, not Unicode
    # separators appearing inside a string literal.
    return "".join(physical_lines(text)[item["start_line"] - 1:item["end_line"]])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--list", action="store_true")
    p.add_argument("--name", help="AST-qualified name, such as Class.method.inner")
    p.add_argument("--line", type=int, help="exact one-based def line, not decorator line")
    a = p.parse_args()
    if a.list == (a.name is not None or a.line is not None):
        p.error("provide --list or a selection by --name and/or --line")
    try:
        text, sha, items = load(a.source)
        if a.list:
            report = {"source_sha256": sha, "definitions": items}
        else:
            item = select(items, name=a.name, line=a.line)
            source = excerpt(text, item)
            report = {"source_sha256":sha, **item, "utf8_bytes":len(source.encode("utf-8")), "source":source}
    except (OSError, ValueError, SyntaxError, UnicodeError, LookupError, RecursionError, tokenize.TokenError):
        p.error("unable to read a unique Python definition")
    print(json.dumps(report, ensure_ascii=True))


if __name__ == "__main__":
    main()

