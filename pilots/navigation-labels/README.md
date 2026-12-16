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
