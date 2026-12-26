# Qualifying documentation by actual release context

A command may be entirely correct in a source checkout and fail after a
successful package installation. This is a bounded positive/negative
control on our own published BatchReceipt beta.2, not an upstream defect.
The release README already distinguishes source examples from the installed
console demo. A correct instruction should preserve that distinction;
merely checking shell/argument syntax cannot establish file availability.

Download the exact public [wheel](https://github.com/aevumworks/batchreceipt/releases/download/v0.1.0-beta.2/batchreceipt-0.1.0b2-py3-none-any.whl)
and [source ZIP](https://github.com/aevumworks/batchreceipt/archive/refs/tags/v0.1.0-beta.2.zip)
from the official release, then run from the CueTax root:

```sh
python pilots/release-context/replay.py batchreceipt-0.1.0b2-py3-none-any.whl source.zip
```

The replay refuses any bytes outside the pinned SHA-256 values. It reads
only the three known source members, uses a private disposable venv,
installs the pinned own wheel with `--no-index --no-deps`, and verifies
the loaded module originates inside that venv. It runs only our own pinned
fixture and package, not arbitrary text embedded in documentation.

Actual native Python 3.12.16 Linux replay:

| Context and command | Observed outcome |
| --- | --- |
| Source example, with original `fixture.py` and `example.json` | Receipt exit 1, producer exit 0, retry `b`; expected incomplete case |
| Same source command in empty directory after wheel install | Python exit 2; script absent, no stage created |
| Installed command `batchreceipt --demo` in empty directory | Exit 0, `demo_ok: true` |

The actual wheel inventory contains the core `batchreceipt.py` module
but neither `fixture.py` nor `example.json`. Both source and installed
examples are valid in the context the documentation declares; they are
not interchangeable. The wrong-context negative test is intentionally
constructed. In a repository instruction audit, **the checked command,
working context, expected exit and output contract belong together**.
Simply moving words into a shell-syntax linter misses this difference.

The separate default offline checks validate the artifact hash gate and
frozen observation report; they do not reinstall the package during CI.
`replay.py` with independently downloaded pinned artifacts is the actual
native installation/execution reproduction. No model calls, customer data,
network access during install, or estimate of agent treatment effects.

## A check can execute cached bytecode from a different source revision

An executable check intended to replace a textual rule must actually
evaluate the approved candidate. The [local cache replay](bytecode_input_replay.py)
uses an isolated temporary module with no dependencies. It changes
`VALUE = "old"` to `VALUE = "new"` (14 bytes each, distinct SHA-256),
then deliberately preserves the source timestamp. Each import is a
fresh Python process using `-I -B`; no prior process or sys.modules
entry is reused.

```sh
python -B pilots/release-context/bytecode_input_replay.py
```

Observed with CPython 3.12.16:

| Initial pyc invalidation policy | Default import after edit | Always check hash | Fresh pycache prefix |
| --- | --- | --- | --- |
| TIMESTAMP | old | old | new |
| CHECKED_HASH | new | new | new |
| UNCHECKED_HASH | old | new | new |

The timestamp control with a two-second changed source timestamp
also imports the new value. The old cache and edited source bytes
remain unchanged across every import. These are intentional
invalidation-policy semantics: `-B` prevents bytecode writes, not
reading existing cache files; always-check-hash does not transform
a timestamp cache into a hash-based cache.

An apparently successful assertion on the old behavior therefore
cannot be attached to the new source SHA merely because a new Python
process ran. Use a fresh approved checkout/cache location for a
source-bound experiment, and record interpreter, import origin,
invalidation policy and observed test verdict. This replay does not
suggest deleting anyone's existing caches, altering global Python
settings, or using an import-time test against an untrusted module.
It is a synthetic execution-input qualification, not an agent
treatment comparison or statistical claim.
