# Trace accounting for the CueTax development pilot

Run `node trace.mjs examples/stale-pass.json` and `node --test`.
The sample is constructed, not an agent session. Its early visible check
passes snapshot A, while a subsequently edited, frozen submission B fails.
The recorder never attaches that pass to B. The final submission passes.
A changed revision can disappear from the final snapshot; that observation
is **not** a measure of thinking, effort, or work that would otherwise be
unnecessary. Equality of first/final snapshots is not evidence of no edits.

## Input: one captured sequence, without treatment labels

- `initial`: file names mapped to baseline SHA-256 strings, plus `required`
  for the paths relevant to that task. File hashes must come from a trusted
  collector. The evaluator does not search user files or model histories.
- `events` retain recorder order with nondecreasing integer `ms`.
  `edit` records a checkpoint containing a path and hash.
- `check_start` captures the current snapshot for an ID; `check_result`
  records delivery of that ID and a status. A check completed in a backend
  but not delivered is not a returned result. IDs cannot be reused.
- `cue` carries `source` (upfront, lookup or feedback). It means delivered
  by the recorder, not read or followed. At most the first exposure is
  recorded in this pilot.
- `first` and `finish` record hidden grader statuses for frozen submissions.
  The trace does not show those labels to the participant and does not
  replace the separate byte-based acceptance checker.

## Next experiment after the three-arm feasibility pilot

Use a 2×2 design: disclose the same short rule up front or not, and deliver
the same deterministic check result after the first edit checkpoint or after
the first formal submission. Generate the check on the same first captured
candidate in all four arms; delayed arms receive that frozen check result
only at the delayed milestone. Record the triggering snapshot and first
frozen submission separately. This defines the intervention without
mistaking a stale result for a new check.

Analyze by assigned arm (not by whether the participant followed a cue).
Report grader error, unreturned checks, missing traces and first-submission
failures; those cases are not “no rework.” Analyze by task type, retain the
rule-irrelevant control, and make no claim that checkpoint churn equals
discarded work. Tiny pilot estimates are feasibility diagnostics only.

Related context: [agent-rules-bench pointer ablation](https://github.com/clirimajeti/agent-rules-bench/blob/main/studies/ablation-pointer.md)
already compares early rule availability with checks present; timing and
feedback delay are still only proposed here, not a novelty or result claim.

## Auditing designated check input

For a recorded intervention, add a top-level
`intervention: {checkpoint, checkId, deliveryPhase}`. Both IDs and the expected
phase come from a predeclared plan rather than agent response. Use
`checkpoint {id}` at the designated stable edited snapshot. This is not
every low-level file write. Add `resultId` to a feedback cue to associate
it with the specific delivered check result.

The summary compares the designated check's actual input to the designated
checkpoint even if the check fails or never returns. It separately reports
observed delivery phase, feedback binding and protocol deviations. A mismatch
does not erase the assignment or change a hidden grader status. Compare the
assigned arms, report deviations separately, and keep unverified observations
in the denominator. Existing traces without an intervention are unchanged.

A development regression has the same first rejection and final pass in
both traces. One late result pertains to the intended first edited candidate,
the other to a later edit. Previously the two summaries were identical.
With designated checkpoints, the latter is now marked as a mismatch without
relabeling either failed check as successful.
