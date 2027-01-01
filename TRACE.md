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

## Repeated checks on one captured snapshot

The snapshot function caches the original sorted-JSON SHA-256 fingerprint
until an actual artifact edit changes its value. The path roster is fixed
by the validated baseline. No-op edits do not invalidate the cache; reverts
do, and the subsequent fingerprint still matches the original bytes.
This changes neither the digest encoding nor the report's interpretation.

A synthetic 10,000-path trace with 500 checkpoints and 500 passing checks,
five actual edits, and completed first/final submissions produced identical
complete reports before and after this change. On Node 24.24.0, three
alternating warmed runs had median **6,809.6 ms → 55.24 ms** (123x).
This is a repeated-check development workload, not a claimed model or
agent speedup. If every snapshot follows an edit, each still requires a
full canonical digest. The test suite exercises 256 combinations of
unchanged values, real edits, no-op edits, reverts, and check/submission
identity; equality is independently checked against the artifact values.

Reproduce the workload in each checked-out version of the repository:

```js
import {summarizeTrace} from './trace.mjs';
import {performance} from 'node:perf_hooks';
const h = n => n.toString(16).padStart(64, '0');
const initial = Object.fromEntries(Array.from({length:10000},
  (_,i) => ['p'+(10000-i),h(i)]));
const events = [];
const append = e => events.push({ms:events.length,...e});
for (let i=0;i<500;i++) {
  if (i%100===0) append({type:'edit',path:'p1',hash:h(10001+i)});
  append({type:'checkpoint',id:'c'+i});
  append({type:'check_start',id:'x'+i});
  append({type:'check_result',id:'x'+i,status:'pass'});
}
append({type:'first',status:'pass'});
append({type:'finish',status:'pass'});
const trace={initial,required:['p1'],events};
summarizeTrace(trace);
const start=performance.now();
const report=summarizeTrace(trace);
console.log(performance.now()-start,report);
```

### Large artifact-roster replay

For rosters of at least 128 artifacts, cache the canonical JSON encoding
of each sorted path/fingerprint entry and update only the changed entry.
Hash 128-entry chunks with the original outer array punctuation. This
preserves the previous SHA-256 byte-for-byte and reuses the existing
unchanged-snapshot cache; small rosters keep their original simple encoder.

Local Node 24 diagnostic, 1,000 edits/check results (all reports identical):
on 2,048 artifacts the three-run median was 3,024→1,286 ms; on 4,096
artifacts 5,558→1,292 ms, relative to a99de59. These are local replay
measurements, not AI inference latency. There is a tradeoff: serialized
entry strings stay resident while the trace is evaluated. The exact
digest oracle covers empty arrays, chunk edges, Unicode, escaped control
characters and lone surrogates.

## Stream long recorder exports as JSON Lines

For saved recorder traces with many individual events, the CLI also
accepts a local JSONL file. The first line is the original trace header
(`initial`, `required`, optional `intervention`, **without** `events`);
every following line is one original event in recorder order.

```sh
node trace.mjs --jsonl recorded.jsonl
```

The same state machine handles event order, snapshot identity,
intervention binding and terminal conditions. UTF-8 is decoded per
complete line; LF or CRLF and an optional final newline are accepted.
Blank records, malformed UTF-8, malformed JSON, incomplete traces,
trailing events and lines larger than 8 MiB fail without a summary.
The existing JSON object API and CLI remain unchanged. Distinct check
IDs, checkpoints and retained artifact revisions still consume memory;
this does not promise bounded total trace state or validate recorder honesty.

Local Node 24.24 Linux control: 500,002 invented events, one repeatedly
edited Unicode path, approximately 58.9 MB of input per format.
The existing JSON parser and JSONL stream emitted the exact same
complete result. Fresh-process `process.resourceUsage().maxRSS`:
347,688 → 48,644 KiB (about 86% lower); one elapsed sample
2,595 → 1,380 ms. This is an invented repetitive recorder workload,
not model timing or a universal memory bound. Reproduce against the
trusted development baseline `f31fe4cea88f3a92186952598849319fe4d6c1b0`:

```sh
node examples/trace-jsonl-benchmark.mjs /path/to/baseline/trace.mjs
```

The benchmark creates only its own temporary traces and checks complete
summary bytes. The independent regression exercises multiple chunk
boundaries, non-ASCII input, designated intervention results, complete
termination, bad lines, and the CLI's refusal to emit a partial verdict.
