# CueTax: rule exposure timing pilot (draft, not run)

**Question.** When the same build check protects every arm, does a short
up-front rule prevent stale generated artifacts enough to justify supplying it
on tasks that do not need it? This is not a trial of deleting instructions,
and it is not a test of CI versus no CI.

## Two tasks from a pinned public repository

Use HandoffCut main commit `8d7483d473cc0ddda6778f440b2e309075144003`. Keep
a local manifest of input file hashes. The trigger task renames the bilingual
Reset button and must keep the generated offline lab synchronized. The
non-trigger task edits one README heading only and must not edit the lab.

Both tasks get identical assignment text across conditions, including the
user-visible expected labels/heading but not how to rebuild. The helper
rule is verbatim and equal length in A and B. In A it also appears in the
dispatched task message; in B only the optional reference file is available;
in C the file is a neutral placeholder. Do not adjust any other guidance,
tool, executable, budget or visible CI differences across arms. Each arm gets
the same pass/fail diagnostics after freezing the first submission and one
revision opportunity. If candidate code execution is unsupported, restrict the
exercise to grading submitted text artifacts and use only a trusted builder.

A vs B estimates the effect of including an available rule up front; B vs C
estimates the effect of making that rule available rather than only returning
the relevant CI diagnostic. Conditioning on whether a B agent opened the
rule destroys the randomized interpretation; report opens descriptively.
The non-trigger task is a control for incidental rule-reading, work and
over-edits, not a counterfactual for the trigger task.

## Freeze, score and stop

- Before agent runs, require matched positive and negative calibration:
  expected outputs synchronize; unchanged, source-only and artifact-only
  outputs fail. Use two comparable phases and reject changed unrelated files
  or non-equivalent logic edits. Score a frozen submitted artifact SHA—
  never the copy a validator regenerated.
- Pilot: 3 fresh runs for each of 2 tasks by 3 treatment groups (18 assigned),
  blocked and shuffled by task and replicate; same model/tool policy and
  budget, no inherited prior conversations or communication. No stopping on
  a preferred aggregate and no replacement after observing outcomes.
- Use opaque run IDs. Store assignment separately and score only sanitized
  artifacts. Derive scoring diffs from the exact pre-assignment baseline of
  each arm, not a shared pre-treatment tree; first verify shared application
  bytes and the entire changed-path scope. See the [native blind-diff control](pilots/release-context/BLIND-DIFF.md).
  Freeze scorer/version and hash the predictions before revealing arms. Keep test and oracle artifacts out of participant roots. A shared
  directory or hidden-looking path does not qualify as isolation; if access
  to other arms/scorer was possible, label the run calibration, not blind.
- Primary: first submission correct per assigned run by task/arm. Secondary:
  repaired correctness, repair passes, task time and tool calls; count actual
  rule/context tokens only if observable, never substitute file size.
  Distinguish infra failures from a model patch that fails and report all
  denominators plus available-case diagnostic counts.
- Freeze a slot/attempt ledger before assignment; preserve valid scored
  failures and unknown scores separately, along with any predeclared
  technical replacement lineage. Do not drop an incomplete randomized
  block after unblinding. The [fixed-panel bound control](pilots/ablation-threshold/README.md#before-the-trial-preserve-missing-score-semantics)
  illustrates a separate 0–8 practical cutoff, not this pilot's binary
  primary endpoint. The [slot-ledger receipt](pilots/ablation-threshold/README.md#bind-the-fixed-panel-to-an-attempt-ledger-before-applying-bounds) separately checks the declared complete roster and predeclared retry rule.
- A useful follow-on hypothesis is that up-front guidance increases trigger
  correctness while on-demand guidance reduces unnecessary effort in
  non-trigger tasks. This small pilot can validate measurement and reveal
  failure modes; do not use its effect sizes alone to recommend removing
  text, declare a winner, or claim broad causal results.

Prior programmatically executable policies and rule-delivery experiments
already exist; this narrower pilot isolates exposure timing with fixed CI.
No model experiment has run; evaluator calibration is not the sample.
