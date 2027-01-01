# A fixed two-point median cutoff is not evidence of an agent effect

Suppose a study randomly assigns nine independent sessions on one fixed
task to three equal arms A (full text), B (relevant text), C (minimal).
Consider the rule "retain a larger text set if either A or B has a
median score at least two points above C." Assume a **sharp no-effect
null**: each session's score would be the same under any assignment.
Holding the nine scores fixed, every balanced assignment of session
identities has equal probability. There are exactly
`choose(9,3) × choose(6,3) = 1,680` assignments.

Run the standard-library enumeration:

```sh
python pilots/ablation-threshold/threshold_audit.py --threshold 2 0 1 2 3 4 5 6 7 8
python pilots/ablation-threshold/threshold_audit.py --threshold 2 4 4 5 5 5 6 6 6 7
python pilots/ablation-threshold/threshold_audit.py --threshold 2 8 8 8 8 8 8
```

| Fixed score pool | Assignments | A − C ≥ 2 | B − C ≥ 2 | Either contrast |
| --- | ---: | ---: | ---: | ---: |
| 0,1,2,3,4,5,6,7,8 | 1,680 | 616 | 616 | 896 (8/15) |
| 4,4,5,5,5,6,6,6,7 | 1,680 | 88 | 88 | 140 (1/12) |
| 8,8,8,8,8,8 | 90 | 0 | 0 | 0 |

The first two pools are illustrative synthetic scores, not measured
model results or estimates of ordinary failure rates. The third mirrors
the all-8 scoring ceiling in the actual [receiver-journal pilot](../receiver-journal/README.md);
that pilot was not randomized, so this calculation is not a statistical
test of its treatments. A ceiling makes the cutoff impossible to attain,
even if different tasks or endpoints would reveal a benefit.

The exact conditional chance of crossing the cutoff depends on the fixed
score pool and on which comparisons are allowed. It is not controlled by
the two-point threshold alone. This is a finite randomization calculation,
not a p-value for an observed allocation or a claim about independence,
model tokens, real effect size or prospective power. Sessions within
scores tied at the same value remain distinct. Do not pool multiple tasks
with different difficulty this way: randomize and analyze within task blocks,
and specify an inference procedure before seeing outcomes. A practical
benefit threshold and uncertainty evidence answer separate questions.

Independent full permutation enumeration for smaller pools verifies the
combination calculation, and an independent JavaScript enumeration of the
two nine-score examples produced the same counts. The tests also check
ties, score order, threshold monotonicity and invalid input.

```sh
cd pilots/ablation-threshold
python -m unittest -v
```

## The same budget, randomized triplets

If the nine runs are actually assigned in three independent blocks,
with one session per arm in each, the assignment space is smaller but
not equivalent to the unblocked design. Preregister the task, rubric,
session conditions, and assignment mechanism. Randomize which fresh
session gets A, B or C independently within each block, then retain
the assignment log separately from blind grading.

For illustration, fix the global statistic before collecting scores:

`T = max(sum(A - C), sum(B - C))`

Under the sharp no-effect null and uniform independent permutations
within each block, enumerate all six orderings per block, retaining
multiplicity when scores tie. Count assignments with T at least the
observed T; divide by the exact assignment count. This is a one-sided
global test for the maximum of the two contrasts, **not** two
arm-specific significance tests. It cannot identify the better arm.

The fixed-final tool accepts 1–24 blocks, integer scores 0–8, and a
separate integer practical median cutoff (default 2). It convolves the
two cumulative integer contrasts and counts all labeled assignments
exactly, including ties, instead of materializing the assignment product.
For 24 synthetic (8,4,0) triplets there are exactly two assignments as
extreme as observed out of 6^24; for (8,8,0) the count is 2^24.
The CLI retains numeric counts when safely representable in binary64 JSON
and emits decimal strings plus `count_encoding` for larger counts.
The design assumptions and distinction between statistical and practical
cutoffs are unchanged.

```sh
python pilots/ablation-threshold/blocked_audit.py '[[8,6,4],[7,5,3],[6,4,2]]'
python pilots/ablation-threshold/blocked_audit.py '[[8,6,4],[5,7,3],[4,6,2]]'
```

| Invented A/B/C triplets | At least observed / assignments | Global exact p |
| --- | ---: | ---: |
| (8,6,4), (7,5,3) | 2 / 36 | 1/18 |
| (8,6,4), (7,5,3), (6,4,2) | 2 / 216 | 1/108 |
| (8,6,4), (7,5,3), (8,8,8) | 12 / 216 | 1/18 |
| (8,6,4), (5,7,3), (4,6,2) | 14 / 216 | 7/108 |
| Three (8,8,8) triplets | 216 / 216 | 1 |

In the fourth case both A and B cross the two-point median threshold,
yet even the global test does not meet a hypothetical predeclared
0.05 cutoff. Two complete triplets cannot reach that cutoff under this
statistic: swapping A and B in every block gives an equally extreme
distinct assignment, so the minimum possible p is at least 2/36. An
all-ceiling block adds six equiprobable permutations without changing
the statistic or its p-value. These are synthetic fixed-score
calibrations, not measured AI effects or a prospective power estimate.

Independent assignment enumeration over all 729 two-triplet score
arrays with values in {0,1,2} verified the counts and the attainable
minimum 2/36. The controls also verify score ties, offsets within a
block, symmetric arm labels and cutoff/evidence disagreement.

This design must be used prospectively: results from earlier
nonrandomized pilots cannot be retroactively treated as randomized
blocks. A nonrejection does not demonstrate equivalence or justify
deleting instructions. Pretest the rubric for score ceilings and
report uncertainty separately from practical effect size; preserve
the blind score and exposure audit. If arm-specific evidence matters,
prespecify an appropriate contrast or perform fresh confirmation.

## Before the trial: preserve missing-score semantics

The earlier practical rule compares **arm medians**. Do not silently
substitute a paired mean or rerun the complete-panel randomization test on
only the surviving blocks. When a required blind score is unavailable,
retain its slot and show exactly what the fixed 0–8 rubric could imply.

```sh
python pilots/ablation-threshold/missing_panel_bounds.py '[[7,7,4],[7,6,4],[7,null,5]]'
```

This invented three-block example has two available B−C differences,
+3 and +2, so their completed-only mean is +2.5. Across the nine possible
completions of the missing B score, the full-panel mean is 0 to 8/3.
However, the preregistered **difference of arm medians** is always between
2 and 3 in this example, so it always crosses a cutoff of 2. These two
estimands answer different questions. A robust practical threshold is
not inferential evidence, and the helper does not compute a p-value,
even if the practical result is determinate.

The exact extrema are attained by setting the missing larger-text
arms to 0 and missing C to 8 for the lower bound, and the reverse for
the upper bound. Because each contrast is monotone in those inputs,
the simultaneous extremes also bound the maximum of the two contrasts.
Tests independently enumerate all 4,096 two-block observed/missing
patterns over a reduced 0–2 rubric and all 46,656 possible completions,
checking the bounds and the either-arm threshold. A fully observed
control agrees with the existing blocked practical cutoff. This is
a synthetic measurement/design check, not a live model experiment.

Keep a slot/attempt ledger frozen separately from opaque graded
artifacts. For each slot, retain the attempt identifier, execution
status and reason, whether the rubric obtained a valid score, that
score if valid, and inclusion/replacement reason. Some errors are
valid user-visible failures and earn a score under a predeclared
rubric. A failed instrument or setup may provide no score. For example,
[Inspect's official scoring policy](https://inspect.aisi.org.uk/scoring-policy.html)
and [error handling documentation](https://inspect.aisi.org.uk/handling-errors.html)
distinguish scored, unscored, and errored cases. This tool is not an
Inspect parser and no Inspect job ran here.

Decide any verified technical replacement policy **before assignment**;
keep original attempts and apply the policy before unblinding. Do not
replace an unfavorable valid submission. If a required score is still
unknown, use null and report the fixed-panel bounds separately from
complete-case diagnostics. The helper assumes every declared block is
present in the input; it cannot discover omitted blocks, validate
randomization or scorer provenance, or authorize a replacement.

## Before interpreting the cutoff: bounded rubric disagreement

Missing scores are only one kind of measurement uncertainty. If independently
justified rubric evidence supports an inclusive integer interval per slot,
a point estimate can cross the practical threshold even when that conclusion
is not robust to plausible scoring. For example, three invented blocks with
A assessments spanning 5–7, B fixed at 5, and C spanning 3–5:

```sh
python pilots/ablation-threshold/score_interval_bounds.py '[[[5,7],5,[3,5]],[[5,7],5,[3,5]],[[5,7],5,[3,5]]]'
```

The point choice A=6 and C=4 in every block crosses the two-point cutoff;
the exact A−C median-difference range is nevertheless 0–4, B−C is 0–2,
and the either-arm rule is undetermined. Inputs can also be literal integer
scores or null (the full declared rubric interval). All declared slots
must be retained. Since an integer median is coordinatewise monotone,
simultaneously selecting A/B lower endpoints and C upper endpoints attains
the global lower bound; reversing those choices attains the upper bound.
No search over large score combinations is needed. Independently enumerating
all 729 two-block interval arrangements on a 0–1 rubric and their 4,096
possible completions confirmed the extrema and decisions.

These are **sensitivity bounds under independently selectable inclusive
score intervals**, not confidence intervals or evidence that two human or
model judges actually disagree. If feasible scores are coupled (for example,
only entire judge scorecards may be used), this rectangular assumption can
be conservative; it does not assert that mixed judge scores are realizable.
Prespecify a justified uncertainty policy, preserve original blinded
scorecards, and do not choose interval widths after seeing the treatment
ranking. The helper computes no significance test and cannot demonstrate
equivalence or justify deleting instructions by itself.

## Scorecards can couple plausible grades across slots

Independent per-slot intervals are deliberately conservative. If the agreed rubric uncertainty means only complete judge scorecards are admissible, the feasible alternatives are coupled. The helper below enumerates three explicit policies on the same fixed panel: one complete judge card for the whole experiment; one complete A/B/C judge triplet per block; and independently selectable per-slot inclusive intervals. It does **not** decide which policy is appropriate or permit choosing a judge after seeing treatment results.

```sh
python pilots/ablation-threshold/coupled_scorecards.py '[[[7,6,5],[7,6,5],[7,6,5]],[[5,4,3],[5,4,3],[5,4,3]]]'
python pilots/ablation-threshold/coupled_scorecards.py '[[[6,4,4],[6,4,4]],[[4,6,4],[4,6,4]]]'
```

For the first invented pair of cards, common score offset changes all grades but the either-arm median contrast is exactly 2 under either coupled policy. The independent-slot interval is 0–4. For the second pair, each entire card crosses the threshold of 2, although the favored arm differs. Selecting one judge separately per block creates four eligible combinations, only two of which cross, giving a contrast range of 1–2. The independent-slot range is 0–2. The result can be determinate under one preregistered scoring policy and undetermined under another.

The tool accepts one to six complete cards on the same one to five aligned blocks, with bounded integer scores. It reports exact conditional ranges and counts of admissible choices, not their probabilities, confidence intervals, significance or power. Equal-valued cards retain multiplicity as distinct choices. The rectangular policy uses the existing independent interval checker. An independent `statistics.median` enumeration checks every 4,096 binary-score panel of two judges and two blocks, compares both coupled policies and confirms rectangular containment. No real judges or model sessions are represented by these synthetic calibrations. Keep original blind scorecards intact; obtain a rubric and admissible coupled policy before unblinding, and do not treat missing grades as zero or drop them. A full scorecard must correspond to the same preregistered ordered block and arm roster; the helper cannot verify that provenance.

## Bind the fixed panel to an attempt ledger before applying bounds

The numerical bounds above cannot detect a missing entire block by
themselves. Keep a separate pinned plan, frozen before assignment,
listing the opaque A/B/C slot IDs within every declared block and the
rubric/replacement policy. After blind scoring and unblinding, review
a separate ledger. Example two-block plan:

```json
{"blocks":[{"id":"first","A":"r1","B":"r2","C":"r3"},{"id":"second","A":"r4","B":"r5","C":"r6"}],"score_max":8,"threshold":2,"replacement_policy":"one_technical_retry"}
```

The ledger is an array with exactly one row per declared slot, each
with its ordered attempt history. This is the shape of one row;
replace the digest with the independently retained attempt evidence
digest (for example, the frozen grading record or technical-error log):

```json
{"slot":"r5","attempts":[{"id":"attempt-5","state":"technical_unscored","score":null,"reason":"technical failure","evidence_sha256":"RETAINED_EVIDENCE_DIGEST"}]}
```

Use `state:"scored"` for any valid rubric score, including zero.
An unstarted slot has an empty attempt list. A scored attempt may never
be replaced. The optional one-retry policy permits at most one second
attempt after a technical-unscored attempt; preserve both. Use
`replacement_policy:"none"` to disallow all retries. A missing slot row
is not an explicit unknown score and prevents forming the panel.

```sh
python -S -B pilots/ablation-threshold/slot_ledger_receipt.py plan.json ledger.json --require-plan-sha256 APPROVED_DIGEST
```

Exit 0 means the exact declared roster is present and the declared
attempt histories conform; the full-panel bounds include nulls.
Exit 1 means missing/extra slot IDs and no bounds; 2 means unsupported
input, duplicate IDs, invalid score/replacement or wrong plan pin.
The receiver is read-only and returns no artifact content. It cannot
prove that assignment really was random or hidden, that a technical
failure was genuine, that referenced digest evidence is authentic or
that a retry took place at the permitted time. Retain and independently
review those records before unblinding. The checker validates a declared
ledger; no model runs were performed.

## Repeated looks are another source of selection bias

The same sharp no-effect null and the same predeclared maximum summed
contrast T can be inspected at several prefixes of a six-triplet
experiment. The probability of crossing a nominal threshold at *any*
look is not the final-look probability. For a fixed synthetic pool, the
exact prefix distributions retain ties with their assignment multiplicity,
then enumerate all 46,656 full assignment paths. This preserves the
dependence between repeated looks instead of pretending they are
independent tests.

```sh
python -S -B pilots/ablation-threshold/sequential_audit.py '[[0,4,8],[0,4,8],[0,4,8],[0,4,8],[0,4,8],[0,4,8]]' --looks '[3,4,5,6]'
```

At nominal alpha 1/20, this synthetic pool gives:

| Rule | Crossing paths / 46,656 | Probability |
|---|---:|---:|
| Final look only | 1,172 | 2.51% |
| Any of looks 3, 4, 5, 6 at nominal alpha | 3,050 | 6.54% |
| Same four looks, equal predeclared alpha split | 872 | 1.87% |

A second heterogeneous example
`[[0,2,8],[1,5,7],[0,3,6],[2,4,8],[1,2,5],[0,3,8]]` gives
2,096/46,656 final, 4,368/46,656 any nominal look and
1,296/46,656 equal alpha split. These calibrations show why a
preregistered stopping rule matters. They are conditional synthetic
sharp-null calculations, not estimates of an agent's effect,
prospective statistical power, or a license to alter a study after
looking at results. Equal splitting is conservative and not necessarily
optimal; the command does not choose a schedule or threshold. It assumes
complete independently randomized triplets and prespecified evaluation.
An independent full prefix enumeration verifies all 27 three-block
pools built from three small score patterns.

### Exact counting without enumerating every full path

The implementation now supports up to 24 complete triplets. At each
prefix it accumulates exact integer multiplicities by the two cumulative
contrasts (A−C, B−C). Two additional state maps retain only paths that
have not crossed their respective earlier thresholds. At a look, the
unconditional distribution sets the global tail boundary; crossing
states are absorbed in the corresponding survivor map. Multiplying
first-crossing prefix counts by the number of remaining assignments
recovers the full-path counts, without assuming independent looks.

The prior exhaustive six-block algorithm and the revised method give
identical reports on both examples above. In single local CPython
3.12 runs, 0.803 s became 0.0044 s for the first pool and 0.808 s became
0.0107 s for the second (illustrative, not guaranteed timing). A 24-block
uniform synthetic pool, looks 6/12/18/24, now counts
4,738,381,338,321,616,896 assignment paths in about 0.10 s locally.

```sh
python -S -B pilots/ablation-threshold/sequential_audit.py "$(python -c 'import json;print(json.dumps([[0,4,8]]*24))')" --looks '[6,12,18,24]'
```

Its fixed-final crossing count is 219,305,811,690,404,842; naive-any
482,257,182,629,546,154; equal-split 128,159,669,841,519,418. These are
again conditional synthetic path counts, not measured AI behavior or
prospective power. The command emits count fields as decimal strings
when total assignments exceed the binary64 safe integer range, with
`count_encoding: "decimal_string"`. Smaller existing reports keep
their numeric count fields. Exact rational probabilities stay strings.

### Exact packed contrast convolution

The fixed-panel global randomization test retains all six labeled
permutations per block. For seven or more blocks, the two contrast
coordinates are represented on a bounded integer grid, translated by
each block's minimum and divided by exact common lattice steps.
Coefficients are stored in an integer with enough bits for the total
assignment count. A shift/add convolution cannot carry into a neighboring
coefficient, nor can the x-coordinate overflow the row stride. Decoding
counts checks that the total is exactly 6^n; the original exceedance
rule and median cutoff are unchanged.

Compared with `c69df1d` on local Python 3.12, all full reports matched
for 24 independently assigned triplets. Three alternating runs:

| Panel | Prior median | New median |
| --- | ---: | ---: |
| Seeded 0–8 heterogeneous scores (Random(389)) | 284.1 ms | 82.7 ms |
| Uniform (8,4,0) | 61.7 ms | 16.1 ms |
| Tied (8,8,0) | 4.55 ms | 5.09 ms |
| Flat (4,4,4) | 0.078 ms | 0.101 ms |

All carry exactly 4,738,381,338,321,616,896 labeled assignments.
The tied/flat controls make the sparse-workload cost explicit.
A separate per-label-total distribution, not the packed contrast
algorithm, checks heterogeneous and tied panels across 1, 3, 7, 12,
and 24 blocks. The existing exhaustive small-panel and decimal-wire
checks are unchanged. This is a computational optimization of the
predeclared statistic, not additional experimental evidence that
instructions improve an agent.

### Exact weighted enumeration for repeated judge grades

The coupled-scorecard helper now groups identical complete cards and,
for the whole-block policy, identical A/B/C triplets within each block.
It multiplies each distinct selection by its original judge-choice
multiplicity. This is not an unweighted deduplication: e.g. three judges
with one triplet and two with another still contribute weights three
and two. It computes twice-median integer contrasts internally,
converting final bounds to exact fractions only when reporting.

The input bounds, output schema, permitted coupling policies and
interpretation of counts are unchanged. It does not infer a scoring
policy, estimate probabilities, or permit choosing favorable judges.

```sh
cd pilots/ablation-threshold
python -S -B -m unittest test_coupled_scorecards
python -S -B benchmark_coupled_scorecards.py
```

With six fictional judges, five blocks, and 7,776 original whole-block
judge selections per panel, an independent exhaustive median oracle
matched every reported bound and selection count. A single local timing
pass measured approximately 151× faster for two distinct complete
prototype cards, 102× for three, and 2.4× for six. The improvement
depends on repetition; these are synthetic calibration timings, not a
claim about real judge frequency or scientific validity. The existing
4,096 binary panels and 64 additional seeded duplicate-card panels also
cross-check the exact complete-card and whole-block policies.

[Observed timings and exact oracle outputs](coupled-scorecard-performance-observed.json).
