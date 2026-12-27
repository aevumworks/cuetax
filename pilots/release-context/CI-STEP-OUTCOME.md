# Effective CI success is not the same as raw step success

An approved job/step roster and a green conclusion still cannot prove
that a required command itself succeeded if its failure was allowed.
The controlled [hosted synthetic workflow](https://github.com/aevumworks/cuetax/blob/70592c30a0068417f81bd289ae3de34528c2c7cd/.github/workflows/step-outcome-replay.yml)
has two jobs. Both run the same fictional probe. One returns 0; the other
returns 17 with `continue-on-error`. A separate step prints the raw
`steps.probe.outcome` and effective `steps.probe.conclusion` together
with the run, attempt and commit from the actual runner context.

The [actual run 52055130171, attempt 1](https://github.com/aevumworks/cuetax/actions/runs/52055130171)
completed successfully. The public jobs API and observed job logs report:

| Job | API job conclusion | API probe conclusion | Logged raw outcome | Logged effective conclusion |
| --- | --- | --- | --- | --- |
| ordinary | success | success | success | success |
| tolerated failure | success | success | failure | success |

The tolerated failure job log records process exit 17. This is a
deliberately isolated synthetic workflow, not the project's verification
gate or a defect in GitHub Actions.

## Reproduce the offline receipt

The [recorded public snapshot](ci-step-outcome-observed.json) contains the
actual run and jobs metadata plus the two observed log markers. The
expected job/step roster and selected raw outcome requirements were
transcribed from the pinned workflow, not inferred from observed success.

```sh
python -S -B pilots/release-context/ci_matrix_receipt.py pilots/release-context/ci-step-outcome-observed.json
python -S -B pilots/release-context/ci_step_outcome_receipt.py pilots/release-context/ci-step-outcome-observed.json
python -S -B -m unittest discover -s pilots/release-context -p test_ci_step_outcome_receipt.py -v
```

The original matrix receipt returns 0 (2/2 effective jobs); the stricter
selected-outcome receipt returns 1 (1/2 raw outcomes). Missing outcomes
also fail the strict check, rather than assuming success; duplicates,
mismatched job/run/attempt/commit/step identity, or a conclusion that
disagrees with the API step make the review unavailable (exit 2).
A positive all-success test is a synthetic control explicitly labeled
as such, not another observed run.

Require raw outcomes only for the steps that actually must pass before
release. A truly optional tolerated step need not be selected. A user
must obtain complete job metadata and the matching logs from a trusted
CI service and bind the explicitly selected job and step. This tool
validates the submitted evidence against an independent plan; it does
not authenticate logs, prove coverage within a successful command, or
infer what a failed test should do. No release action or live API call
is performed by the offline receipt.
