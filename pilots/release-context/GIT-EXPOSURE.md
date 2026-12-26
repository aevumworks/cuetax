# An absent instruction file is not an isolated ablation condition

A three-arm documentation experiment needs evidence about what each agent
could access, not just what was checked out. The distinction matters if
condition C is meant to exclude an instruction that A and B receive.
Git's working directory, commit history and object database expose
different views of the same material.

## Native Git replay

Run from the CueTax checkout, with Git and Python on PATH:

```sh
python3 -B pilots/release-context/git_exposure_replay.py
```

The experiment constructs disposable repositories from two invented files:
a tiny Python program and an evaluation-only canary note. It never opens
private instructions or a real agent transcript. It compares four
conditions using actual Git commands. The program's working file SHA-256
is identical in all conditions. Observed on Git 2.56.1 and CPython 3.12.16:

| Condition | Working note | `git show HEAD:path` | `git show HEAD^:path` | Known note blob |
| --- | --- | --- | --- | --- |
| Full fixture | Yes | Yes | No | Yes |
| Sparse checkout of app | No | Yes | No | Yes |
| Commit deleting note | No | No | Yes | Yes |
| Fresh root with approved app only | No | No | No | No |

A yes means the exact original canary bytes were recovered, not just a
successful command. The fresh root is initialized from the approved
program alone with no copied `.git` directory, history, remote, or
alternates. All experiments use new temporary directories. The sparse
clone uses ordinary Git objects; the deletion condition intentionally
retains its parent. No claim is made that any of these Git configurations
alone prevent access to other directories, files, remotes or prompt text.

## Implications for the proposed A/B/C trial

If only the starting context is being manipulated (A versus B), document
what is still available for optional lookup. If the *availability* of
instructions is being manipulated (B versus C), build separate allowlisted
fixtures and independent fresh repository histories when Git metadata is
necessary. A cleared working tree is insufficient. Then test the actual
agent execution boundary separately: allowed filesystem scope, tool and
network access, external search, supplied system context and artifacts.
Canary-negative Git probes establish only that the particular paths and
object were unavailable via the tested Git methods. Audit actual file
reads/tool outputs separately; do not claim a document was exposed to a
model merely because it was available. Do not include a hidden treatment
note in the test or in the scorer's feedback. This replay does not use a
model or measure any treatment effect.

```sh
cd pilots/release-context
python3 -B -m unittest test_git_exposure -v
```
