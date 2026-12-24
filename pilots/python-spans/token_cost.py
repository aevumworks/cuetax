"""Measure literal source-token costs for declared static retrieval scenarios."""
import argparse
import ast
import json
from pathlib import Path
import statistics
import sys

from audit import DEFINITIONS, physical_lines, read_sources


def measure(sources, count):
    files = full_once = 0
    rows = []
    for src in sources:
        src = src.replace("\r\n", "\n").replace("\r", "\n")
        naive = src.splitlines(keepends=True)
        physical = physical_lines(src)
        full = count(src)
        full_once += full
        files += 1
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, DEFINITIONS):
                start = min([node.lineno] + [d.lineno for d in node.decorator_list])
                old = count("".join(naive[node.lineno - 1:node.end_lineno]))
                span = count("".join(physical[start - 1:node.end_lineno]))
                rows.append((full, old, span))
    if not rows or any(r[0] <= 0 for r in rows):
        raise ValueError("the selected sources have no countable definitions")
    ratios = sorted(r[2] / r[0] for r in rows)
    return {
        "files": files, "definitions": len(rows),
        "full_file_once_per_file": full_once,
        "full_file_per_definition": sum(r[0] for r in rows),
        "naive_spans_per_definition": sum(r[1] for r in rows),
        "decorator_physical_spans_per_definition": sum(r[2] for r in rows),
        "median_fraction_of_file": statistics.median(ratios),
        "p95_fraction_of_file": ratios[(95 * len(ratios) + 99) // 100 - 1],
        "span_more_than_entire_file_count": sum(r[2] > r[0] for r in rows),
        "median_full_tokens": statistics.median(r[0] for r in rows),
        "median_span_tokens": statistics.median(r[2] for r in rows),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("file_list", type=Path)
    args = parser.parse_args(argv)
    try:
        import tiktoken
        with args.file_list.open("rb") as f:
            raw = f.read(65_537)
        if len(raw) > 65_536:
            raise ValueError("file list exceeds budget")
        paths = raw.decode("utf-8").split("\n")
        if paths[-1] == "":
            paths.pop()
        encoding = tiktoken.get_encoding("o200k_base")
        result = measure(read_sources(args.root, paths),
                         lambda value: len(encoding.encode_ordinary(value)))
        result.update(encoding=encoding.name, tokenizer_version=tiktoken.__version__)
        print(json.dumps(result, sort_keys=True))
    except (ImportError, OSError, UnicodeError, ValueError, SyntaxError) as exc:
        print(f"measurement unavailable: {type(exc).__name__}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
