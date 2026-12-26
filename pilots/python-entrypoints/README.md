# Command syntax is not an import-context guarantee

A documentation snippet can be syntactically correct and refer to exact
approved source bytes while launching in a different import context.
[CPython's command-line documentation](https://docs.python.org/3.12/using/cmdline.html)
distinguishes script-directory and current-directory path insertion,
environment ignoring, site initialization and isolated mode.

The native replay creates three disposable directories: an application
with an entry script and a sibling helper, a synthetic environment
directory with a same-name helper and harmless site marker, and an
unrelated working directory. Both helpers are invented, separately
identified strings. All subprocess PYTHON* variables are cleared then
only the synthetic PYTHONPATH is set; the probe returns no paths or
environment contents. The script's bytes are unchanged across arms.
The script-file mode starts with unrelated cwd; the module mode runs
from the application directory.

CPython 3.12.16, actual 16 invocations:

| Flags | Helper when invoked as a file | Synthetic site hook | Module entry starts from app directory? |
| --- | --- | --- | --- |
| default | sibling | yes | yes |
| -S | sibling | no | yes |
| -E | sibling | no | yes |
| -P | environment | yes | no |
| -I | missing | no | no |
| -P -S | environment | no | no |
| -E -S | sibling | no | yes |
| -I -S | missing | no | no |

The synthetic site-hook absence under -E/-I does not establish global
site initialization was disabled. Under -P -S, the script starts and
imports from the real supplied PYTHONPATH but the synthetic site hook
does not execute. Under -I, direct file execution starts but its
sibling helper cannot be imported; module startup fails entirely.
This is **not** a sandbox, permission control or agent performance
experiment, and it does not measure how often these pitfalls occur.
All fixture files are removed afterwards.

Two native replays produce byte-identical [observations](observed.json).
The test enforces which helper is selected, marker reach, entry startup
and exit status.

```sh
cd pilots/python-entrypoints
python -B replay.py
python -B -m unittest -v
```

## Practical context record

A real independent source ZIP trial of
[ByteBoundary](https://github.com/aevumworks/byteboundary/archive/5d449de36351abf7bd465d67418e3c5e58a53ecd.zip)
in a clean extracted root found `python -I -B decomposition_digest_replay.py`
failed to import the sibling `decomposition_digest` module; the documented
`python -S -B decomposition_digest_replay.py` completed the million-byte
digest comparison without site packages. Neither invocation is a sandbox.
The latter is deliberately a source-checkout invocation, not a claim
that untrusted PYTHONPATH is safe.

A minimum useful command receipt should specify the entry mode, exact
working directory, dependency context, expected output, and actual
imported-module origin where it matters. Record a real check rather
than inferring from a successful syntax check or the word "isolated".
