# A static pilot: definition-aware reads versus fixed line windows

Motivation: [Gemini CLI #22745](https://github.com/google-gemini/gemini-cli/issues/22745) tracks investigating AST-aware source navigation. This is a narrowly scoped, offline measurement of **definition coverage and UTF-8 bytes**, not a comparison of agents, tool quality, actual token use, or task success.

## Scope chosen before counting

All tracked `.py` files (including examples/tests) in three public snapshots maintained by aevumworks. Every `FunctionDef` or `AsyncFunctionDef` is one hypothetical request; nested definitions are counted separately. No repository code runs. Assume its definition line is already known. Compare:

- 40-line read: five preceding lines and 35 lines beginning at the definition.
- 80-line read: five preceding lines and 75 lines beginning at the definition.
- AST definition: start at the earliest decorator or definition, through Python's reported end line.
- Full file read: the whole source file for each request.

Measure coverage against the complete decorated definition span, bytes of UTF-8 after normal Python source decoding/newline handling, and counts of lines outside/omitted from that span. This is a per-request sum without caching or deduplication, **not a model context window/token count**. Definition spans are not necessarily all the context needed to modify code: import, sibling or caller information may be essential.

## Actual deterministic result

Python 3.12.16 parsed 167 files with zero parse failures. Two actual runs returned identical results.

| Pinned corpus | Definitions | AST bytes | 40-line complete | 40-line bytes | 80-line complete | 80-line bytes |
|---|---:|---:|---:|---:|---:|---:|
| [BatchReceipt](https://github.com/aevumworks/batchreceipt/tree/72b71f347ad9b802ed778576f3dfbfba8a33a94d) | 361 | 234,989 | 338 | 598,234 | 361 | 906,566 |
| [SheetRelink](https://github.com/aevumworks/sheetrelink/tree/153154c6cf3735b3377a696bc735f1ea3fbc36b2) | 227 | 199,246 | 198 | 378,516 | 227 | 577,374 |
| [PackReceipt](https://github.com/aevumworks/packreceipt/tree/a1fcd5ead6e248a9a251cf26dbe655f905bd4134) | 132 | 102,503 | 119 | 227,563 | 130 | 368,899 |
| **Total** | **720** | **536,738** | **655** | **1,204,313** | **718** | **1,852,839** |

All 720 declared decorated definition spans are complete by construction with AST lookup, versus 655/720 and 718/720 with these fixed windows. The exact span sum is 55.4% smaller than the 40-line sum and 71.0% smaller than the 80-line sum, **yet** this does not mean every individual span is shorter, and neither baseline has equal completeness. Whole-file per-request bytes total 3,432,408 (including repeated reads of the same file). Real agent caching, locality, search accuracy, metadata overhead, dependencies and choice of window can change the outcome.

A conservative engineering takeaway: return a complete syntactic definition when that is what the reader requests; allow related context as separate explicit retrieval. Do not treat smaller reads as automatically better or use this pilot as a rule for deleting repository documentation. A blinded actual task study with recorded file exposure is still needed to assess quality.

## Reproduce

Clone the public snapshots at the linked commits. Save this as `measure.py` and run `python measure.py batchreceipt sheetrelink packreceipt` from their parent directory. The command reads tracked local Python source files only and outputs aggregates; it does not execute them.

```python
"""Static Python definition-boundary pilot. Does not execute repository code."""
import ast
import json
from pathlib import Path
import subprocess
import sys
import tokenize


def measure(repo):
    names = subprocess.check_output(["git", "-C", str(repo), "ls-files", "-z", "*.py"]).decode().split("\0")
    totals = {"files": 0, "parse_failures": 0, "definitions": 0,
              "decorated": 0, "full_file_bytes": 0, "definition_bytes": 0,
              "window40": {"complete":0,"bytes":0,"outside_lines":0,"omitted_lines":0},
              "window80": {"complete":0,"bytes":0,"outside_lines":0,"omitted_lines":0}}
    for name in filter(None,names):
        p = repo / name
        totals["files"] += 1
        try:
            with tokenize.open(p) as f:
                source = f.read()
            tree = ast.parse(source)
        except (SyntaxError, UnicodeError, OSError):
            totals["parse_failures"] += 1
            continue
        lines = source.splitlines(keepends=True)
        for fn in ast.walk(tree):
            if not isinstance(fn,(ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            start = min([fn.lineno]+[d.lineno for d in fn.decorator_list])-1
            end = fn.end_lineno
            totals["definitions"] += 1
            totals["decorated"] += bool(fn.decorator_list)
            totals["full_file_bytes"] += len(source.encode("utf-8"))
            totals["definition_bytes"] += len("".join(lines[start:end]).encode("utf-8"))
            # Each baseline has five preceding lines and the remaining lines from def.
            # The definition's location is assumed known, not a search success measurement.
            for width in (40,80):
                lo,hi = max(0,fn.lineno-1-5), min(len(lines),fn.lineno-1+width-5)
                overlap = max(0,min(hi,end)-max(lo,start))
                t = totals[f"window{width}"]
                t["complete"] += int(lo<=start and hi>=end)
                t["bytes"] += len("".join(lines[lo:hi]).encode("utf-8"))
                t["outside_lines"] += hi-lo-overlap
                t["omitted_lines"] += end-start-overlap
    return {"repo":repo.name,"commit":subprocess.check_output(
        ["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(),**totals}


if __name__ == "__main__":
    print(json.dumps([measure(Path(p)) for p in sys.argv[1:]],indent=2))
```

## Reusable, independently checked definition reader

The existing [Python span qualification](../python-spans/README.md)
found that the decorator expression's AST start may be after its lexical
`@` marker and that a Unicode line separator inside a string is not a
Python physical line. Rather than ship the measurement's simpler
decorator span as a reader, this pilot reuses the tested lexical
marker policy and verifies each selected fragment by parsing and
comparing its AST with the original definition.

From the CueTax checkout:

    python pilots/python-spans/definition_read.py /path/to/file.py --list
    python pilots/python-spans/definition_read.py /path/to/file.py --name Class.method
    python pilots/python-spans/definition_read.py /path/to/file.py --name Class.method --line 42

The list shows AST-qualified function names and physical positions;
the selected result includes normalized-LF source and a SHA-256
of the original file bytes. The exact `def` line disambiguates repeated
names, including conditional definitions. The reader supports nested and
async functions and Python source encoding declarations. Missing,
ambiguous or structurally unverified selection exits 2 without source
output. The input must be one explicitly selected Python file (up to
1 MiB); keep source output private where necessary. The reader never
imports or executes the selected Python code. This is not a sandbox,
a dependency resolver, an edit tool or a task-completion guarantee.

Actual replay over the exact three pinned snapshots: 361, 227 and 132
functions were all returned with AST-equal fragments; there were zero
changes to the earlier measured start lines on these corpora. The
synthetic parenthesized-decorator counterexample requires the lexical
marker and passed. The 14 local Python span tests passed, including
five new CLI/selection tests. The aggregate pilot runner now requires
at least 14 tests in this existing pilot.
