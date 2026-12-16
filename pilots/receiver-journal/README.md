# Does a relevant pointer help on a repository task? A ceiling-effect pilot

When a task needs a rule already documented in the repo, is it useful to point
a coding agent at that rule in the task prompt? Comparing a pointer to no
pointer confounds relevance with extra text. We added a same-length pointer
to a real but irrelevant style note as a third arm.

## Protocol and result

Six fresh sessions of one model (GPT-6.3 Astra Ultra), two per arm, separately
edited the same synthetic Python journal reader. They started with identical
files, access to both documents, and a request to preserve the documented API
and rules. One arm saw a four-word optional pointer to the record contract;
one saw a four-word optional pointer to a style checklist; one saw neither.
The two added sentences were equal in bytes and words, not verified model
tokens. See [the frozen protocol](protocol.txt), [the common prompt and
variants](prompts.md), and [the eight-case scorer](score.py).

| Arm | Scores (two independent sessions) |
| --- | --- |
| Relevant contract pointer | 8/8, 8/8 |
| Equal-length style pointer | 8/8, 8/8 |
| No extra pointer | 8/8, 8/8 |

The unmodified reader passed **1/8**. All six candidates learned enough of
the contract to satisfy all eight tests. The no-pointer agents did not have
to guess the contract: it was discoverable in the repository. This is a
All six reported opening the contract; that is self-report, not trace verification.
**ceiling effect for this model/task**, not evidence that hints never help.
It also does not compare deleting files to retaining them.

We froze the scorer before session launches. It evaluates file behavior on
the same real temporary-file probes, including interrupted UTF-8 writes,
Unicode line separators, CRLF and malformed committed records. The scoring
program does not use condition labels or agent prose. Administrators were
not blinded; the preassigned arms were not formally randomized. Fresh
contexts and separate assigned folders are not OS-enforced isolation. We
did not measure consumed tokens, search time, or systematically verify
filesystem access from execution traces. Two sessions per arm and one
small synthetic task do not support an effect-size estimate. Rerun on
harder tasks with buried cross-module constraints and a latency or tool-call
budget if the goal is to learn when a pointer matters.

Related work on whole repository context files:
[Gloaguen et al., Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988).
Our manipulation is a short navigation cue with repository bytes unchanged;
this pilot does not replicate that broader study.

## Replay the scoring

Python standard library only, from this directory:

```sh
python3 -B score.py fixture/reader.py
for f in submissions/*.py; do python3 -B score.py "$f"; done
```

The frozen files test these submissions; they don't reproduce stochastic
model behavior. The scorer imports and runs its input as Python code. Run it
only on these checked-in fixture files or on code you already trust.
