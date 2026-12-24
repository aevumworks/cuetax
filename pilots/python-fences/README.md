# Qualification: Python snippets need a declared execution context

A documentation instruction such as "make examples runnable" cannot be
verified using only a lexer or AST parse. Compiling a module checks scope
conditions that AST construction can accept. A notebook-like cell can
legitimately allow top-level await, whereas a normal script cannot.

This optional local checker selects only exact `python` and `py`
CommonMark fences, requires their declared count, and compiles each
independently. It never executes, imports, or evaluates the compiled
objects or the Markdown commands.

```sh
python -m pip install markdown-it-py==3.0.0
python pilots/python-fences/check.py YOUR.md --expect-blocks 3 --cell-block 2
python -m unittest discover -s pilots/python-fences -v
```

Here the second selected fence is explicitly declared cell-compatible;
the first and third must compile as ordinary scripts. Select this
declaration from the intended usage **before** evaluating the examples.
A cell qualification uses CPython's top-level-await compilation flag;
it is not a full notebook kernel, import validation, or a runtime test.
The command reports ordinal and line locations, not snippet contents.
Exit 0 means the declared snippets compiled, 1 means syntax was rejected,
and 2 means incorrect coverage or invalid input. Snippets intended as
incomplete fragments may need a different, explicit qualification.

## Actual public SDK Markdown comparison

At official [Google Antigravity SDK Python revision 97c5c53](https://github.com/google-antigravity/antigravity-sdk-python/tree/97c5c53d0741c601ea8c2401497cad3b5ee8dc98),
with CPython 3.12.16 and markdown-it-py 3.0.0:

| Selected document | Python fences | AST parse accepted | Ordinary scripts compile | Compile with top-level await allowed where required |
| --- | ---: | ---: | ---: | ---: |
| Root README | 13 | 13 | 4 | 13 |
| Skill's getting-started Hello World Markdown | 4 | 4 | 0 | 4 |

The root README's first two Python blocks are configuration examples
whose top-level async context requires a different compilation mode.
The separately supplied complete `examples/getting_started/hello_world.py`
compiled as an ordinary script. No upstream code, authentication,
tool calls, or model was executed.

The last column is a diagnostic contrast, not the authors' declared
context or a suggestion to mark every failed block as a cell. These
counts do not establish 13 actual user-facing defects; fragments can
be intentional. A meaningful CI contract specifies context first,
then detects accidental syntax regressions. No agent ablation, task
completion, skill quality or context savings were measured.
