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

## Which tests actually distinguish the supplied rules?

This follows the clause audit without running any new agent sessions.
We enumerate the existing 96 fully specified policies, evaluate all ten
existing cases, and exhaustively consider every subset of those cases.
Each policy has a signature: the ordered list of its ten verdicts.
This is a finite test-suite reduction exercise, not a claim that these
tests prove equivalence of arbitrary implementations.

| Objective | Minimum cases | Number of minimum subsets |
| --- | ---: | ---: |
| Identify just the original target policy | 4 | 1 |
| Identify just the alternative precedence policy | 5 | 1 |
| Preserve every distinction among all ten-case signatures | 7 | 2 |

The ten-case rubric yields 45 distinct signatures from 96 hypotheses.
Only 24 hypotheses have a unique signature; the other 72 share a
signature with at least one alternative. Thus even the full suite is
not a universal identifier of these six rules.

The original-target minimum contains the exact-boundary, wrong-sink,
missing-time, and coexisting-conflicting-and-correct cases. The
alternative-target minimum also needs the wrong-fingerprint case.
This matters: a minimal suite for one target cannot automatically
serve as a proof that another contract is uniquely specified.

The global seven-case minimum preserves all 45 original signature
classes; it cannot split classes the ten original cases fail to split.
An independent pair-separation check verifies all 990 distinguishable
class pairs and proves no six-case subset suffices. The same monotonic
minimum check is applied to both targets.

```sh
python3 -B minimum_suite.py | diff -u minimum-suite-observed.json -
python3 -B -m unittest test_minimum_suite -v
```

The full [observed report](minimum-suite-observed.json) names every
minimum subset. Use this type of check to see whether executable tests
can distinguish a *defined set* of plausible rules before removing prose.
It does not measure agent effectiveness, prompt cost or real-world
regression coverage. Retain a clause or add a new distinguishing test
if the supplied observations do not uniquely identify the intended policy.

## Repair the missing distinctions, then minimize the stronger suite

The earlier 45 classes are not all of the distinguishable behavior in
this finite rule menu. When wrong fingerprints are ignored, conflict
precedence cannot affect the result: the evaluator never sets its
corrupt flag. Consequently the 96 fully specified hypotheses have at
most 72 distinct behaviors, even if any valid row list is supplied.

The original ten-case suite contains nine signature groups with four
distinct canonical policies each; the other 36 groups each contain
one. Because one additional case returns only one of three verdicts,
it cannot split a four-policy group into four. At least two new cases
are necessary, even if the case contains many rows.

We exhaustively evaluate 256 single-row candidates: both clock fields
independently missing, below, exactly at, or above the cutoff, with
sink, nonce, version and fingerprint each matching or not matching.
The compact audit tracks the 108 distinct-semantic policy pairs that
the existing cases fail to separate. Two new single-row tests suffice:

- A matching identity and fingerprint with both clocks missing.
- A matching identity and fingerprint with receive time missing and
  production time exactly at the cutoff.

Adding these to the original ten cases reaches 72 distinct signatures,
matching the semantic upper bound. Thus equality of the extended
signatures coincides with the specific equivalence in the evaluator,
for the finite policy menu. The two-case extension is minimal by the
three-verdict lower bound. Exhaustive minimization of the resulting
12 cases yields two eight-case suites preserving all 72 classes, one
more case than the prior seven-case minimum that preserved only 45.

```sh
python3 -B extend_suite.py | diff -u extension-observed.json -
python3 -B -m unittest test_extend_suite -v
```

The [observed report](extension-observed.json) contains the full
candidate rows and eight-case sets. An independent pair oracle
verifies all 2,556 pairs of distinct augmented signatures and confirms
no seven-case subset of the augmented twelve suffices.

This is a proof about the existing synthetic evaluator and its
enumerated policy menu, not a general protocol-verification method.
It does not assert that prose is never necessary, or that these cases
cover defects outside the modeled rule choices. No new agent trial
was conducted.

### Minimal is not resilient to a skipped check

The separation guarantee above assumes every retained test returns an
observation. A test that is skipped, times out, or is unavailable is not
the same as an explicit UNKNOWN result from the tested policy.

```sh
python resilience_suite.py | diff -u resilience-observed.json -
python -m unittest test_resilience_suite -v
```

For the original ten-column table of 45 observable signature classes,
there are 990 unordered pairs. Count a pair as fragile if the two
signatures differ on exactly one retained test. That pair becomes
indistinguishable if that one observation is absent. The audit compares
all subsets that still separate the 45 classes, using pairwise difference
bit masks. A direct-projection oracle independently checks the frontier:

| Retained test count | Fewest fragile class pairs |
| --- | ---: |
| 7 (minimum) | 105 |
| 8 | 87 |
| 9 | 84 |
| 10 (full) | 84 |

Even the full suite cannot tolerate an arbitrary single missing test:
omitting either `exact boundary` or `missing time` collapses 18 classes
(45 to 27). The nine-case optimum matches the full suite on this
single-omission metric, while the minimal seven-case suites are more
fragile. These are exact properties of the declared finite table,
not estimates of real CI skip rates or language-model behavior.
The audit separates duplicate full signatures from distinctions that
become ambiguous only after omissions. For a real CI suite, keep
explicit evidence that required checks actually ran; do not automatically
remove a rule or test based on these synthetic counts.

### Distinct mixed cases can repair the single-omission gap

The single-row catalog from the earlier extension contains 256 rows.
Together with the ten original tests, it gives 153 distinct outcome
columns on the 72 semantic classes. Yet 24 class pairs differ in only
one column; all differ solely in conflict precedence. A correct row
and a conflicting row must coexist to reveal this interaction.

We enumerate all 16,384 two-row candidates with opposite fingerprint
match statuses. Same-kind pairs cannot reveal precedence. To avoid
counting a repeat of the same semantic test as redundancy, discard a
column if its verdicts on all 72 classes equal an existing column.
There are 119 nonempty distinct coverage masks for the fragile pairs.
No single new distinct column separates all 24 pairs. Two suffice:
one mixed case with receive time absent and production time early,
and the reverse clock pattern. They add two distinct outcome columns
and each covers 18 of the 24 pairs, with twelve in common.

The resulting 155-column catalog distinguishes all 72 classes even
when any one column is absent. An independent direct-projection
check verifies all 155 omissions, rather than relying only on the
pairwise-distance calculation.

```sh
python -B mixed_resilience.py | diff -u mixed-resilience-observed.json -
python -B -m unittest test_mixed_resilience -v
```

The two-case extension is minimal **within the enumerated two-row
catalog and distinct-column rule**, not a minimum-size robust overall
suite. It is a finite toy proof, not evidence that real CI failures
are statistically independent, that all policies outside the menu
are covered, or that agents can safely ignore prose.

### Thirteen cases, with a solver-independent optimality certificate

The 155 semantic columns are a candidate catalog, not a proposed CI
suite. Binary set multicover asks for a smallest subset in which every
pair of the 72 classes is distinguished at least twice. A SciPy 1.17.0
MILP search selected 13 columns. All 13 single-omission projections
independently retain 72 signatures; removing any column permanently
makes that smaller suite fail the two-observation requirement.

The lower bound is also **exactly 13**. We save a compact integer dual
certificate, so SciPy, floating-point optimization and an exhaustive
155-column subset search are not needed to verify the result:

- Assign nonnegative weights to 11 class pairs, scaled by two. Their
  weights sum to 15.
- For each catalog column, sum the weights of the pairs it distinguishes.
  The sum is at most two, except two columns granted an additional
  allowance of two each. The verifier checks all 155 inequalities.
- A robust suite distinguishes every weighted pair at least twice,
  requiring at least 30 weighted observations. A suite of `k` distinct
  columns contributes at most `2k+4`. Thus `k >= 13`.

The saved 13-case witness and this lower bound establish the minimum
within the declared catalog, including the two mixed cases from the
previous section. The certificate uses exact Python integers.

```sh
python -B minimum_robust.py | diff -u minimum-robust-observed.json -
python -B -m unittest test_minimum_robust -v
```

This demonstrates how to distinguish a compact executable policy
rubric from a resilient one without claiming statistical independence
or generalizing to unseen rules, production failures, or real agents.
