# When does a pointer pay for itself? A two-read navigation pilot

Does a short repository hint still help when document titles are already
informative? This pilot separates selection of evidence from use of evidence.
It measures two decisions in order: which two notes to read, then what
executable policy to propose for a synthetic receipt classifier.

Six fresh GPT-6.3 Astra Ultra sessions saw meaningful document titles in a
two-read task. Two got a pointer to the two actual contracts, two got an
equal-length pointer to unrelated docs, and two got neither. All six chose
both contracts, even the two sent the distracting pointer. After observing
this ceiling, we ran an explicitly **exploratory** second block of six fresh
sessions with the same contracts and IDs, but opaque titles (Note 1, Note 2,
etc.). The same two-read budget applied. The cue sentences match in bytes
and format; note payload lengths differ and no token budget is implied.

| Inventory | Cue | Both contracts found | Executable policy scores |
| --- | --- | ---: | --- |
| Descriptive | Relevant | 2/2 | 10/10, 10/10 |
| Descriptive | Irrelevant of same length | 2/2 | 10/10, 10/10 |
| Descriptive | None | 2/2 | 10/10, 10/10 |
| Opaque | Relevant | 2/2 | 10/10, 10/10 |
| Opaque | Irrelevant of same length | 0/2 | 5/10, 5/10 |
| Opaque | None | 0/2 | 5/10, 5/10 |

All four opaque runs missing the contracts abstained on **all** fields.
The conservative default then returned UNKNOWN for all ten cases. This
happened to be correct for five because five were genuinely unsupported.
Do not confuse a 5/10 score here with having found or implemented half
the rules. All twelve runs copied the present control value and reported
the omitted value as absent. That checks basic response behavior,
not isolation or the absence of leakage.

The possible practical lesson is narrower than “write more agent
instructions”: descriptive names may do the job when the relevant files
can be identified cheaply. Adding a pointer made a difference when we
deliberately removed this metadata and allowed only two reads. These are
small, preassigned blocks, not a randomized real-repository study. A root
operator manually supplied only the two requested documents to each session;
we did not audit outside tool access or impose OS isolation. No agents edited
a real repository in this task. We did not measure runtime or model tokens.
The second block was chosen after the first, so treat the contrast as a
mechanism worth testing, not an estimated effect size.

## Replay the collected evidence

```sh
cd pilots/navigation-labels
python3 -B score.py | diff -u expected.json -
```

[Prompts](prompts.md) and [document texts, requests, answer objects and cases](evidence.json)
are available. The scorer imports no model code and uses no condition label
when grading a submitted policy. The replay recomputes the scores of these
collected answers, not fresh language-model behavior.

## Follow-up audit: perfect policy scores had a no-read shortcut

The first item in **each** response menu was the original contract's correct
choice. A policy that selects all six first options, without reading anything,
gets **10/10**. Enumerating all 96 fully specified policies gives just one
perfect policy on the original contract, and it is this shortcut. This
limitation does not change which documents the twelve sessions actually
requested. It means the original scores alone cannot establish that the
agents used the document contents to construct their answers.

We kept the **policy menu order** fixed and changed one clause of the furnished
contract: when a matching row and a conflicting row coexist, the alternative
contract prefers YES instead of CONFLICT. The first-option policy now scores
**9/10**, missing exactly this case. Each contract separately has one perfect
policy; no single fixed policy is perfect on both (maximum **19/20** combined).

We checked the response to that clause in six fresh no-tool sessions of the
same model at the same effort, giving the contract directly rather than
measuring file discovery. Both sessions under each furnished contract returned
the correct precedence flag and scored 10/10 on that contract. The two
no-contract sessions left all six fields UNKNOWN, as requested; they are not
scored against an undisclosed rule. This shows sensitivity to a one-line
instruction **in this prompt task**. It does not retroactively prove document
use in the original navigation experiment. It is an exploratory follow-up,
not a cost estimate, real-repository task, or randomized study.

Reproduce from this directory:

```sh
python3 -B clause_audit.py | diff -u clause-audit-observed.json -
```

[Follow-up prompts and submissions](clause-prompts.md) are recorded separately.
