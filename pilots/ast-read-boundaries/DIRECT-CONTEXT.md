# Complete definition is not complete dependency context

Follow-up to the [720-definition boundary pilot](README.md). We asked
a separate, narrower question on the same three pinned public
repositories: how many direct top-level functions reference names
with additional direct declarations in their own module?

## Contract and measurement

Only functions defined directly in the module body are selected
(ordinary and async). CPython's `symtable` supplies names marked
global and referenced in the corresponding function scope. For each,
include its definition and every matching direct top-level function,
class, import, plain/annotated/augmented assignment declaration in
the same file. Deduplicate overlapping physical lines within the
query. Imports are represented by the statement, not the imported
module. This is a conservative syntactic **candidate context**,
not runtime name resolution or proof that a declaration is necessary
for a real task.

Nested scopes' own references, decorators/defaults executed in the
outer scope, transitive dependencies, conditional declarations,
wildcards, attributes and dynamic imports are not resolved.
Unmapped referenced names can be builtins or external/dynamic names;
their presence is not evidence of a name error.

## Actual results

Python 3.12.16; all 167 tracked Python files from the previous snapshots
were read but not executed. All 335 direct top-level functions mapped
to their corresponding symbol tables. Repeated executions produced
identical aggregate results. Using the existing lexical decorator and
physical-line policies also produced identical counts.

| Repo | Direct functions | At least one additional local declaration | Definition bytes | With direct declarations | Full-file bytes per query |
|---|---:|---:|---:|---:|---:|
| BatchReceipt | 138 | 108 | 128,813 | 221,714 | 633,261 |
| SheetRelink | 132 | 116 | 135,062 | 241,288 | 620,141 |
| PackReceipt | 65 | 54 | 61,729 | 89,076 | 317,526 |
| **Total** | **335** | **278** | **325,604** | **552,078** | **1,570,928** |

On this selected corpus, about 83% of direct functions reference at
least one additional direct module declaration. Adding this candidate
context costs roughly 69.6% more UTF-8 bytes than definition-only,
but still uses about 64.9% fewer bytes than reading the whole file
for every query. At least one global name was not represented in
the direct declaration map for 277 functions, including ordinary
builtins. These measurements are not token counts, cached query costs,
agent performance, or a claim of sufficient context. They explain
why even an AST-perfect snippet reader needs separate ways to inspect
related declarations.

## Reproduce

Use the same repository snapshots linked in the previous pilot.
Save the script beside CueTax's `pilots/python-spans/audit.py`, or
place that directory on PYTHONPATH, and pass the three local source
checkout directories. No project source is imported or executed.

```python
"""Static direct module-name context cost on trusted Python source."""
import ast
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import symtable
import sys
import tokenize
from audit import physical_lines, decorator_markers, token_start


def names(target):
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target,(ast.Tuple,ast.List)):
        return [n for x in target.elts for n in names(x)]
    if isinstance(target,ast.Starred):
        return names(target.value)
    return []


def declared(node):
    if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.Import):
        return [a.asname or a.name.split(".")[0] for a in node.names]
    if isinstance(node, ast.ImportFrom):
        return [a.asname or a.name for a in node.names if a.name!="*"]
    if isinstance(node, ast.Assign):
        return [n for t in node.targets for n in names(t)]
    if isinstance(node,(ast.AnnAssign,ast.AugAssign)):
        return names(node.target)
    return []


def span(node, markers):
    start = token_start(node, markers) if hasattr(node,"decorator_list") else node.lineno
    return set(range(start-1,node.end_lineno))


def measure(repo):
    paths=subprocess.check_output(["git","-C",str(repo),"ls-files","-z","*.py"]).decode().split("\0")
    result=dict(files=0,unmatched_scope=0,functions=0,other_decl_functions=0,
                unresolved_name_functions=0,own_bytes=0,with_direct_declarations_bytes=0,
                full_file_bytes=0,additional_declarations=0)
    for name in filter(None,paths):
        with tokenize.open(repo/name) as f:
            text=f.read()
        tree=ast.parse(text)
        mod=symtable.symtable(text,name,"exec")
        tables={(t.get_name(),t.get_lineno()):t for t in mod.get_children()
                if t.get_type()=="function"}
        result["files"]+=1
        assignments=defaultdict(list)
        for stmt in tree.body:
            for n in declared(stmt):
                assignments[n].append(stmt)
        lines=physical_lines(text)
        markers=decorator_markers(text)
        for fn in tree.body:
            if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):
                continue
            table=tables.get((fn.name,fn.lineno))
            if table is None:
                result["unmatched_scope"]+=1
                continue
            referenced={s.get_name() for s in table.get_symbols()
                        if s.is_global() and s.is_referenced()}
            result["functions"]+=1
            own=span(fn,markers)
            expansions={id(stmt):stmt for n in referenced for stmt in assignments.get(n,[])
                        if stmt is not fn}
            extra=set().union(*(span(stmt,markers) for stmt in expansions.values())) if expansions else set()
            extra-=own
            result["other_decl_functions"]+=bool(extra)
            result["unresolved_name_functions"]+=bool(referenced-set(assignments))
            result["additional_declarations"]+=len(expansions)
            result["own_bytes"]+=sum(len(lines[i].encode("utf-8")) for i in own)
            result["with_direct_declarations_bytes"]+=sum(len(lines[i].encode("utf-8")) for i in own|extra)
            result["full_file_bytes"]+=len(text.encode("utf-8"))
    return {"repo":repo.name,"commit":subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(),**result}


if __name__=="__main__":
    print(json.dumps([measure(Path(x)) for x in sys.argv[1:]],indent=2))

```
