# Python definition-span qualification

Reading only a function or class can save input space, but a lossy
span is not equivalent to its original definition. This is a structural
negative control for context-selection experiments, not a token-use or
agent-performance measurement.

## Actual public source

OpenAI Python SDK commit
[`3e432ed070623e8b2ea7e131d06b297ca0d36b73`](https://github.com/openai/openai-python/tree/3e432ed070623e8b2ea7e131d06b297ca0d36b73).
CPython 3.12.16 parsed 442 tracked Python test files (6,080,058 bytes)
using the standard library. The scope includes class definitions and
ordinary/async function definitions, including nested ones.

Each candidate span is independently parsed and its AST dump (excluding
location attributes) compared with the original node. Nested fragments
are placed inside an inert `if True:` block for parsing only; no source
is imported, compiled to executable bytecode, or run.

| Selection policy | Exact AST | Not exact |
| --- | ---: | ---: |
| Definition line to end, Python str.splitlines | 4,221 | 6,029 |
| Include earliest decorator-expression line, str.splitlines | 10,216 | 34 |
| Same decorator-aware start, normalized LF physical lines | 10,250 | 0 |

6,003 of the definitions had decorators, adding 15,044 lines in total
when the spans include the earliest decorator-expression line. These
definition ranges overlap, so the line count is not unique input cost.

A real boundary case appears in
[`tests/test_streaming.py`](https://github.com/openai/openai-python/blob/3e432ed070623e8b2ea7e131d06b297ca0d36b73/tests/test_streaming.py)
(Git blob `99c32c5c2dba20278c01946daf3a3591657ad144`):
887 Python physical lines, but 888 str.splitlines fragments because a
literal U+2028 occurs within the source. All 34 remaining mismatches
occurred in this file and were corrected by splitting only on LF.
The other 441 files had equivalent physical and splitlines boundaries.
These are extraction-policy errors, not SDK defects.

## Reproduce

From the CueTax checkout, obtain that exact public SDK revision in a
separate stable directory, then list exactly the tracked Python test
files:

```sh
git -C /path/to/sdk ls-files 'tests/*.py' > files.txt
python pilots/python-spans/audit.py /path/to/sdk files.txt
python -m unittest discover -s pilots/python-spans -v
```

Use a UTF-8 LF-separated file list. The audit reads only explicit paths,
refuses noncanonical paths and symbolic links below the root, and
limits the input to 500 files, 1 MiB per file and 8 MiB total.
It emits aggregate counts, not definition text. It is intended for a
stable trusted source checkout, not a filesystem sandbox.

## Limits

Even AST equality of the fragment is not semantic equivalence:
imports, enclosing scope, other definitions and comments can matter.
The earliest decorator **expression** can begin after its physical
`@` token (e.g. a parenthesized multilined decorator). The tests include
this counterexample; the current policies conservatively report a
nonexact result. These aggregate counts do not establish how much
context an agent needs, how many tokens can be saved, or whether an
AST-aware tool will improve task performance. No upstream code is
modified, no contributor request is made, and no source snippets
are bundled.

[Static token-cost follow-up](TOKEN-COST.md): measure literal source
costs under explicit per-definition and per-file read scenarios using
one real tokenizer, without claiming model context or task quality.
