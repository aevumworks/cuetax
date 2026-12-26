# Score condition-relative candidates, not experimental setup changes

A documentation ablation can expose its treatment to a grader even if
branch names, commit SHAs and commit notes are removed. The candidate
might have made exactly the same code change in all arms but be compared
against a *shared pre-treatment* tree that still contains another arm's
instruction material. The diff itself then reveals treatment text.

## Native Git calibration

```sh
python3 -B pilots/release-context/blind_diff_replay.py
```

This disposable synthetic scoring repository has three recorded arm
baselines. Their single application file has identical starting bytes;
only the invented guide differs. All three candidates make the same
application edit. We compare actual Git diffs against both the shared
pre-treatment tree and each exact arm baseline. Observed Git 2.56.1:

| Candidate | Files in common-base diff | Treatment text visible there | Files in own-baseline diff | Treatment text visible there |
| --- | --- | --- | --- | --- |
| A (full) | app.py | No | app.py | No |
| B (related) | app.py, guide.md | Yes | app.py | No |
| C (minimal) | app.py, guide.md | Yes | app.py | No |

All three own-baseline diffs, with the synthetic Git `index` headers
removed, are exactly byte-identical. All three commit messages also
contain a deliberately obvious invented arm label; those are not part of
the projected diff. A negative control has the correct app edit but
also edits the guide during execution: the scope check refuses the
candidate rather than silently filtering out its disallowed change.
A second control actually changes the app differently, and still has a
different scoring diff after projection.

The experiment does not remove or redact code lines to make candidates
look identical. It checks the *entire* changed-path set relative to the
recorded treatment baseline **before** giving the scorer the selected
ordinary text diff. The application baseline bytes themselves must
agree across arms. The synthetic scorer's allowlist is independently
chosen, not inferred from what a candidate changed. A scope violation
remains an observable outcome under the predeclared rubric, not a reason
to drop the candidate from its assigned denominator.

This is a scoring-view calibration only: it deliberately uses a single
synthetic repository as a scorer-side view, not as evidence of isolation
between participants. A real blinded trial must keep separate exact
arm/input hashes, preserve the full submitted artifacts for audit,
prevent access to the assignment ledger, and separately address leakage
in changed content, filenames, build artifacts or tool outputs. Removing
index headers from these small ordinary text patches is not a generic
anonymizer, a security boundary or a proof that a real judge cannot infer
the arm. No model, private instruction file or real transcript was used.

```sh
cd pilots/release-context
python3 -B -m unittest test_blind_diff -v
```

## Scorer-side attributes can collapse distinct candidate code

A second native Git 2.56.1 control used the same approved source baseline
and two different ordinary UTF-8 code edits, one right and one wrong.
The scorer worktree's untracked attribute file marked the scored path as
binary. The actual committed candidate scope did not change, but Git's
default diff output became a binary summary for both candidates. Removing
the index hashes made those two summaries byte-identical.

| Scorer view | Distinct candidate results remain distinct? |
| --- | --- |
| Ordinary native text diffs | Yes |
| Native binary summaries, index headers removed | No |
| Bounded ordinary-text projection with explicit text diffs | Yes |

The fixed synthetic scorer checks exact before/after tree entry types and
blob bytes, requires ordinary UTF-8 files without NUL (1 MiB each), and
explicitly requests text diffs only after that qualification. Both
projected outputs exactly match the corresponding ordinary worktree
outputs; a genuinely binary candidate is refused rather than coerced.
The full changed-path scope check remains in place. This is calibration
for small ordinary text code artifacts only, not a universal diff
normalizer, participant sandbox or judge anonymizer. Fully freeze scorer
configuration and preserve independent artifact hashes for real trials.
