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
