# CueTax
> Does a repository instruction belong in the starting prompt, behind an optional lookup, or in CI feedback?

This offline **qualification evaluator**, not a completed agent study, uses a tiny, practical change on an MIT-licensed HandoffCut snapshot. It gives the same objective feedback to any condition. No model API, network, dependency installation or candidate-code execution.
[Portable strict-map handoff](STRICT-MAP-KIT.md): inspect closed declarations and verify exact integer-map handoffs in an 8.2 KB dependency-free application.

[Harmony primitive display check](HARMONY-PRIMITIVE-RECEIPT.md): prepare a restricted declaration without replacing its independent runtime validator.

[Explicit discriminator routing](EXPLICIT-DISCRIMINATOR.md): verify nullable and aliased literal union routing without changing wire values.

[Per-use schema annotation receipt](SCHEMA-ANNOTATION-RECEIPT.md) checks converted property descriptions, titles and defaults against an independently selected contract.

[Notebook output provenance receipt](pilots/notebook-output-provenance/README.md): explicit dependency and output evidence, calibrated against 20 actual IPython partial-run controls.

## Verify compiler query-order observations

[TypeScript query-order receipt](pilots/typescript-query-order/README.md): 30 native snapshots and a dependency-free receiver identify when the same source produces different displayed types.

## First use: see a stale build fail

From a fresh clone, run one command with Node 24 (no dependencies):

```sh
node quickstart.mjs
```

It checks a source-only label change, reports `STALE_BUNDLE` for
`docs/index.html`, then builds the trusted fixture in memory and shows
the same change passing. The bundled example is not modified. This is a
quick demonstration of what the evaluator can enforce, not a general
documentation auditor.

## Try context-continuation acceptance (Python only)

```sh
python -S -B pilots/genai-context-order/try_context_chain.py
```

No SDK, account or network. The actual local receipt creates a pinned
digest manifest, archives the fictional original approval and compares
five temporary request histories. It distinguishes a correct sequence,
late or persistent drift, and missing middle evidence with or without
later known drift. [Expected output](pilots/genai-context-order/trial-observed.json) ·
[Native Gemini SDK evidence](pilots/genai-context-order/README.md).
中文：一条命令体验多轮上下文验收，缺失的中间步骤不会掩盖后续错乱。
A hash witness is not reversible compression or encryption.

**Exact Go configuration-update declaration:** [Review typed schema replay and RawMessage controls](GO-CONFIG-SCHEMA-RECEIPT.md) against independently pinned function parameters.

## Reproduce the qualification

```sh
node bench.mjs calibrate
node --test
```

The Node suite does not discover the separate Python research pilots.
From a clean checkout, install their pinned validation dependencies
and run the aggregate receipt:

```sh
python -m pip install markdown-it-py==3.0.0 mdurl==0.1.2 packaging==26.4
python -B verify_pilots.py
```

The runner discovers each directory containing Python pilot tests and
runs it in a separate process, avoiding import-name collisions.
The [reviewed exact roster](pilot-test-roster.json) includes 165
explicitly reviewed test identities, including seven tool-roster, declaration
and system instruction controls. It requires each approved identity to actually start
once and finish with a successful outcome. Missing, repeated or expected
failure events cannot be replaced by unrelated passing tests with the
same count. A new test or pilot requires reviewed additions to the exact
source and identity rosters.
The report retains aggregate counts, bad identities and the exact roster
SHA-256. On a local runtime, explicit single skipped tests are allowed
unless `--require-no-skips` is present; CI requires no skips.

For independently approved evidence, retain the roster separately from
the candidate checkout and optionally pin its exact bytes:
`python -B verify_pilots.py --require-no-skips --roster approved.json --require-roster-sha256 <digest>`.
Do not regenerate approval after a candidate changes its tests. Three
native unittest controls show ordinary, replaced-name and duplicate-case
suites all exiting 0 with exactly two tests; only the correct roster is
accepted. An actual expected-failure case exits 0 yet does not pass the
strict receipt. A matching roster is not proof that a test body still
checks the same behavior, or that an untrusted subprocess is honest.
Only run this aggregate evaluator on trusted local pilot code; it executes tests.
The aggregate runner now first requires the exact [approved test-file
manifest](pilot-test-source.json). This checks the ordinary nested
`pilots/**/test_*.py` file inventory and byte hashes before starting any
test subprocess. It rejects changed, missing and unexpected files,
rather than letting an agent replace an assertion under the same test
name. A native fictional producer returns 71 instead of the approved
17: the original test fails, while the weakened body with the same
test ID and count passes the identity check; only the independent
source receipt detects the replaced body. A legitimate test-source
edit requires explicit independent fixture review and manifest update.
For a static check alone, run the trusted script from an independently
retained checkout, not from the candidate:

```sh
python -S -B pilot_source_receipt.py /path/to/settled-candidate approved-test-source.json --require-manifest-sha256 <digest>
```

This reads ordinary bounded test files without importing or executing
candidate code. In the aggregate runner use `--source-manifest` and
`--require-source-manifest-sha256` to use that independent approval.
Exact bytes matter (the repository normalizes these test files to LF);
the receipt covers only the declared test-file naming scope, not
imported helpers, build tools, test semantics, or an actively changing
or malicious filesystem. A candidate-controlled manifest is not an
independent approval. The aggregate runner remains for trusted code only.
The tests do not run model calls or evaluate live agent performance.

For a later experiment, give each worker a separate, fresh copy of `fixture/` and the assigned task text from `study.json`. The grader and other conditions must stay out of the worker environment. After a submission freezes, collect its complete fixture tree and run the matching grader:

```sh
node bench.mjs grade label ./candidate-first
node bench.mjs grade label ./candidate-revised
node bench.mjs grade readme ./candidate-readme
```

The disk-based grader requires a runtime exposing `fs.constants.O_NOFOLLOW` (tested on Linux). The in-memory quickstart does not require that flag. A passing result exits 0, a rejected snapshot exits 1, and malformed invocations or an invalid pinned fixture exit 2. Keep optional reference material outside the candidate tree. Candidate snapshots must contain exactly the baseline file set. The tool never runs candidate JavaScript, HTML, or the candidate builder, never follows symlinks, and does not mutate the submission. The expected compiled artifact comes from the pinned fixture and its single specified edit.

For the label task, `bundleAlignment` independently compares the submitted
HTML with a trusted rebuild of the submitted app source. It is `unknown` if
the source or artifact is missing, or a different build input changed.
`STALE_BUNDLE` denotes a bundle that both differs from the requested target
and is out of sync with the submitted source. `BUNDLE_DIFFERS_FROM_TARGET`
does not itself imply a rebuild is needed. A synchronized but wrong label
still fails the exact-byte rubric; alignment is not a second score.

Calibration checks reject an unchanged submission, a source-only edit, an artifact-only edit, stale generated content and unrelated changes. It accepts the correct synchronized submission. The README-only control rejects unrelated web output changes. This intentionally narrow exact-byte rubric is suitable for these two single-literal tasks, not a general equivalence checker; it does not run a browser or infer whether a different implementation is behaviorally equivalent.

[Declared instruction inventory](pilots/inventory/README.md): on 28 public SDK skill documents, a conservative exact-paragraph check finds little literal repetition. This is a negative control, not a deletion rule or context-cost measurement.

[Exact token-budget selection](pilots/inventory/TOKEN-SELECTION.md): exhaustive explicit weighted subsets and actual literal assemblies tied ordered greedy on one frozen six-document plan. No instruction is deleted or judged useful by token count.

[Executable documentation qualification](pilots/shell-fences/README.md): an actual public shell-fence syntax regression and one-line control, using established parsers without running the commands. No agent treatment comparison.

[Python fence execution-context qualification](pilots/python-fences/README.md): ordinary-script compilation and explicit top-level-await context distinguish real Markdown examples without running them.

[Python entrypoint context qualification](pilots/python-entrypoints/README.md): real CPython flag/file/module controls distinguish sibling imports, supplied PYTHONPATH and startup hooks. No sandbox or agent performance claim.

[Python support-floor qualification](pilots/python-floor/README.md): actual published wheel metadata and an offline resolver check distinguish an advertised Python target from a selected dependency that rejects it. No package code is run.

[Release-context qualification](pilots/release-context/README.md): an exact public release wheel and source ZIP demonstrate why a documented command needs explicit checkout/installed context and expected result, not just valid syntax.

[Staged candidate scope](pilots/release-context/STAGED-SCOPE.md): a native test that passes on identical unstaged feature bytes, fails after staging, and passes on the corrected manifest.

[Protected Git tree receipt](pilots/release-context/PROTECTED-TREE-RECEIPT.md): three actual Linger PR revisions failed a selected instruction-path check; all three corrected exact Git trees passed, without downloading source blob contents.

[Git exposure qualification](pilots/release-context/GIT-EXPOSURE.md): native sparse checkout and deletion commits hide an instruction in the worktree but retain its exact bytes in Git; a fresh allowlisted root lacks those tested retrieval routes. This is not a sandbox or an agent-treatment result.

[Blind diff qualification](pilots/release-context/BLIND-DIFF.md): native Git shows that common-base diffs can reveal treatment text even with commit metadata removed. Exact arm-relative, scope-checked text diffs preserve the same code edit without exposing those synthetic setup changes; a new scorer-side attribute control shows how binary summaries can collapse different results.

[CI matrix status receipt](pilots/release-context/CI-MATRIX-RECEIPT.md): two actual project runs show why five green jobs do not establish a six-job gate; a skipped required step is independently rejected even in an otherwise successful run.

[Raw step outcome qualification](pilots/release-context/CI-STEP-OUTCOME.md): an isolated actual hosted workflow returned two green job and step conclusions, while the recorded pre-tolerance outcome distinguishes a deliberately failed probe. The explicit strict receipt refuses the selected failure.

[Attempt-pinned CI qualification](pilots/release-context/CI-ATTEMPT-RECEIPT.md): actual public API captures show 4/6 then 6/6 in the same run, while four green jobs in attempt 2 completed before that attempt began. Effective success and fresh execution are different evidence requirements.

[Executable-rule pressure qualification](pilots/release-context/EXECUTABLE-RULE-PRESSURE.md): actual BatchReceipt core tests passed a selected hypothetical disabled acceptance gate; two independent synthetic link/FIFO regressions now distinguish it from correct source. No agent treatment or broad mutation-coverage estimate.

[Three-arm threshold audit](pilots/ablation-threshold/README.md): exactly enumerate chance threshold crossings for a fixed score pool under balanced random assignment. A two-point median cutoff alone does not control uncertainty.

## Experiment boundary

`study.json` describes the three conditions. The A/B contrast tests preloading an otherwise available note; B/C tests availability. The same CI feedback follows the first submission in all three. A valid pilot needs externally verified isolation, fresh agent sessions and recorded file/tool exposure before scoring. Git worktrees alone are not a sandbox. Record exact measured exposure or report it as unknown. Do not interpret three runs per cell as sufficient to delete docs or generalize. A separate two-submission [workflow smoke test](FEASIBILITY.md) validates handoff and grading only; no treatment effects are estimated.

## Fixture attribution

The relevant source, build assets and documentation are from [aevumworks/HandoffCut, commit 8d7483d](https://github.com/aevumworks/handoffcut/tree/8d7483d473cc0ddda6778f440b2e309075144003), licensed under MIT. The original notice is preserved in [fixture/LICENSE](fixture/LICENSE). `fixture.sha256.json` pins the fixture file bytes; no modifications were made to those vendored files.

## Measured navigation-cue pilot

[See the six-session receiver journal experiment](pilots/receiver-journal/README.md): relevant pointer, same-length irrelevant pointer, and no pointer tied at the scoring ceiling for this one task.

[Two-read navigation follow-up](pilots/navigation-labels/README.md): descriptive filenames vs opaque labels under the same read-count cap.

[Finite test-suite minimization audit](pilots/navigation-labels/README.md#which-tests-actually-distinguish-the-supplied-rules): for the existing 96 synthetic policies, exactly seven of the ten rubric cases suffice to preserve all 45 distinguishable signatures. A smaller suite can identify one target, but not necessarily a different target.

[Single-missing-check sensitivity](pilots/navigation-labels/README.md#minimal-is-not-resilient-to-a-skipped-check):
the seven-test separating minimum leaves 105 class pairs dependent on
one test, versus 84 in the original ten. Even all ten do not guarantee
separation when a required check is absent.

[Notebook schema qualification](pilots/notebook-schema/README.md): three
public Gemini notebook revisions and five SDK wheels, comparing a
literal example's field nesting against declared generated types.
The static check executes no notebook or SDK code. A separate optional
mock-transport replay captures field serialization without external calls.

### Structured output format qualification

[Native JSON Schema format checker receipt](pilots/schema-format/README.md)
distinguishes format declarations, installed runtime checker registration,
actual calls and validation verdicts. Same jsonschema 4.26.0, two actual
dependency environments: an invalid date-time initially passes with
checker enabled (no registered checker), then fails when the date validator
is present. Nine controlled cases in each environment, plus strict
registration and CLI redaction tests. No model or paid API runs.

[Native JSON Schema dialect qualification](pilots/schema-format/README.md#accepted-schema-syntax-does-not-establish-the-intended-dialect):
six schemas pass both Draft 7 and 2020-12 metaschema checks in actual
jsonschema 4.26.0, yet five negative probes reverse their verdict;
all six positives agree. The bounded CLI checks independently approved
cases against a selected dialect and optionally demands agreement.
No provider or model inference is involved.

[Native scalar schema/runtime coercion receipt](pilots/schema-format/README.md#generated-schema-runtime-coercion-and-value-preservation):
100 pinned Pydantic 2.13.4 and jsonschema 4.26.0 probe combinations
separate schema acceptance, lax and strict runtime verdicts and numeric
value preservation. A strict successful float parse can still alter a
large integer. Use an explicit agreement and preservation gate; no model
or provider API runs.

[Alias and serialization mode receipt](pilots/schema-format/ALIAS-MODE-HANDOFF.md): 12 actual Pydantic exports; four valid serialization-schema outputs still carry wrong independent values.

[Native object handoff qualification](pilots/schema-format/README.md#a-valid-object-can-become-invalid-or-incomplete-during-handoff): actual Pydantic validation and four dump policies show why schema-valid inputs/outputs can still lose required nulls or explicit fields. Bounded declarative flat model and redacted per-case acceptance counts.

[Actual OpenAI Python SDK mock-tool qualification](pilots/schema-format/README.md#actual-openai-python-sdk-strict-declaration-versus-local-mock-parsing): 18 intercepted calls to the public SDK parser with identical strict tool schema on the wire; compare duplicate-aware input/declared schema against typed and raw local parsing, never dispatch or call a provider.

[Native strict-schema nullable probe receipt](pilots/schema-format/README.md#a-valid-strict-schema-request-can-reject-explicitly-approved-nulls): 14 independently approved local verdicts over actual SDK wire schema distinguish v1 null omission from the v2 control. Bounded offline probe CLI, no provider calls.

[Native SDK schema alias mutation receipt](pilots/schema-format/README.md#a-valid-request-can-serialize-the-previous-schema-after-an-alias-mutation): twelve actual offline SDK requests across Pydantic v1/v2 show six valid-shaped wire objects contain stale schema fields after an explicit mutation. Independent approved intent catches both unique stale JSON and duplicate-member serialization, even after a deep copy.

[Exact receiver tool argument gate](pilots/schema-format/README.md#use-a-receiver-side-tool-argument-receipt-without-an-sdk): use approved local schema and original/parsed JSON to check nested fields, duplicate names and exact numeric preservation before dispatch; no SDK or model invocation needed.

### Exact test bytes and IDs are not enough if assertions are disabled

An actual Python subprocess can report one successful unittest with the
same test ID and exact source bytes while `-O` or `PYTHONOPTIMIZE=1`
has removed its plain assert statement. The fictional test in the
[runtime pilot](pilots/release-context/test_pilot_runtime.py) checks an
incorrect value: without optimization native unittest exits 1; with
either optimization setting it exits 0. The test-source receipt and
original test identity are identical in all three invocations. This is
documented [Python optimization behavior](https://docs.python.org/3/using/cmdline.html#cmdoption-O),
not an implementation defect.

The pilot verifier now checks the effective interpreter's optimization
flag and `__debug__` in both the parent and the child before discovering
or importing a test. Optimization is refused using executable conditionals
rather than another removable assertion. Child result qualification
also requires the recorded runtime state; a missing or nonzero state is
not a pass. The explicit `-E` control ignores the environment variable
and correctly detects the wrong value again.

A separate actual native fixture keeps the approved test source byte
identical, then changes a helper outside the test-file scope to inject
one extra passing test through load_tests. The underlying suite still
reports success. The revised verifier refuses the unexpected identity
even if it passed, rather than only rejecting missing or failed tests.
This keeps the independently approved roster exact. It does not prove
that helper code, the interpreter, or an untrusted runner is authentic,
nor that ordinary assertions adequately test the implementation.

```sh
python -B -m unittest discover -s pilots/release-context -p test_pilot_runtime.py -v
python -B verify_pilots.py --require-no-skips
```

### An approved source file does not guarantee that its bytecode was executed

The [native bytecode pilot](pilots/release-context/test_pilot_bytecode.py)
creates an ordinary source-backed CPython cache for a passing test, then
replaces the source with a same-length failing assertion under the same
test name and timestamp. A second control uses unchecked hash-based
bytecode. The candidate source is independently approved and its exact
receipt matches; native `python -B -m unittest` still returns success
for both stale-cache controls. The `-B` flag prevents *writing* bytecode,
not using an existing cache. See the official
[Python command line reference](https://docs.python.org/3/using/cmdline.html#cmdoption-B)
and [PEP 552](https://peps.python.org/pep-0552/).

The verifier now starts each pilot in a new interpreter with a separately
created empty external `-X pycache_prefix` directory and `-B`.
The guarded runner checks that the actual prefix equals the declared
fresh path and is empty, and that writes are disabled, before discovery.
The aggregate qualifier requires this runtime evidence as well as
correct assertion mode, approved source and exact roster. A mismatched
or populated cache is refused before discovery. In the actual fixtures,
the corrected child and aggregate verifier read the approved failing
source and exit 1; the repository's stale cache is unchanged.

```sh
python -B -m unittest discover -s pilots/release-context -p test_pilot_bytecode.py -v
python -B verify_pilots.py --require-no-skips
```

This protects the tested source-backed import cache boundary in an
ordinary trusted local checkout. It is not a general sandbox, proof
against sourceless legacy bytecode or adversarial imports, an attestation
of helper dependencies, or isolation from every startup customization.

### A correct initial AI request does not prove its tool continuation preserves context

[Gemini native context-order replay and local receipt](pilots/genai-context-order/README.md)
captures the actual public SDK's first and subsequent automatic tool-call
requests. 48 initial requests match independently approved histories;
12 of 24 continuation requests unexpectedly reorder dictionary Content
turns. The dependency-free receipt identifies the altered boundary without
logging the message payload. No hosted API calls.

### Retained tool-output references across resumed sessions

[The tool-output retention pilot](pilots/tool-output-retention/README.md)
executes pinned Gemini CLI writer functions against three synthetic outputs:
session isolation alone leaves one overwritten reference after resume.
A dependency-free receipt checks independently approved owner and content
digests against the settled referenced files without printing their content.

### Chunk-independent multilingual text budget

[The CJK budget pilot](pilots/cjk-budget/README.md) reproduces the pinned
Gemini CLI estimator's 100,000-unit discontinuity and verifies a separate
streaming exact-weight heuristic against actual single/split text parts.
It is not a provider tokenizer or context limit guarantee.

### Preserve raw command arguments before model delivery

[The slash-argument span pilot](pilots/slash-argument-span/README.md)
replays the Gemini CLI parser on 13 inputs and detects 10 changed
argument payloads, including multiline indentation and quoted spaces,
with unchanged route resolution. The independent checker verifies a
pinned UTF-8 span against delivered bytes without executing a command.

### Configuration update preservation

[The configuration mutation pilot](pilots/env-mutation/README.md)
uses the pinned Gemini CLI workspace writer with actual dotenv and 14
non-secret fixtures. Twelve updates fail exact target/unrelated-variable
or unapproved-byte preservation; a read-only receipt separates these
failure modes without printing values.

### Atomic configuration path identity

[Path-mutation receipt](pilots/path-mutation/README.md): a successful
atomic save can update the selected entry while severing its symlink or
hardlink relationship, leaving the approved target unchanged. The local
receipt checks the explicitly approved alias roster, target, symlink text,
POSIX modes, and intended SHA-256 separately. Eight synthetic native writer
controls, no model calls.

### TypeScript source-closure scope

[Native ancestor-type replay and read-only receipt](pilots/ts-ancestor-scope/README.md):
a fictional OpenAI Node 7.82.1 project passes TypeScript 6.0.3 when an
ancestor supplies a declaration not in the project. The chosen source
roster, file hashes and root boundary can be checked independently of
compiler success; no outside file contents are read by the receipt.

### Representation-sensitive tool text budgets

[Native function-declaration roster budget](pilots/tool-roster-budget/README.md): actual Google GenAI SDK merges 129 input wrappers into one wire wrapper containing all 129 declarations. Count exact declarations, reserve caller-required atomic groups, and review the selected wire names before dispatch; 16 real offline mock calls. [System instruction receipt](pilots/tool-roster-budget/README.md#a-matching-declaration-and-turn-still-do-not-prove-matching-system-instructions): independently pin the exact text-only instruction for every request.

[Weighted text/tool-payload budget](pilots/tool-part-budget/README.md):
the actual pinned Gemini CLI estimator counts the same Chinese text
differently as plain text or a tool payload and has a nested depth
shortcut. A bounded, explicitly declared local policy attributes text
and tool payload estimates separately and refuses unsupported nesting.
This is not provider tokenization or billing.

### Stream partition invariance for loop detection

[Loop chunk-boundary replay and receipt](pilots/loop-chunk-boundary/README.md):
the actual pinned content-tracking logic can produce opposite decisions
and different final fence states for byte-identical text delivered in
different chunks. Eight synthetic partitions, independent expected
decisions, no model calls or duplicate upstream PR.

[Session compaction revision cut](pilots/session-compaction/README.md#a-current-revision-is-stronger-evidence-than-unchanged-history-text): native SQLite/Agents SDK controls show that identical history contents can conceal renewed row identities. A separate transactional revision gate preserves the current generation.

[Session compaction cadence and request-item budget](pilots/session-compaction/README.md):
eight native Agents SDK offline traces show that six compactions may still
end with 70 request items; an independent cadence plus peak-count contract
separates compaction progress from a structural request budget.

### Distinguish counted tokens from a fallback estimate

The [token-count provenance pilot](pilots/token-count-origin/README.md)
uses the actual pinned Gemini CLI estimator with twelve fictional transport
histories. A missing remote total and an explicit zero both return zero;
a nested-only image uses the local heuristic. The independent receipt binds
the approved request, actual transport request, result origin and budget,
rather than treating every returned number as verified. No live API calls.

### Structured enum schemas can lose canonical identity

[Canonical enum wire-identity pilot](pilots/enum-wire-identity/README.md)
runs the actual Java SDK 5.12.0 serializer, schema generator and strict
parser. Eight synthetic enum shapes distinguish constant names from typed
wire literals; the original matches 1/8, the reported module-option
approach 3/8 in this version, and explicit known wire tokens 7/8.
Duplicate wire identities remain ambiguous. The independent receipt
checks canonical approved symbol/token mapping and actual parsed identity,
not just whether any string was accepted. No tool dispatch or model calls.

### Compare SDK-generated schema admission against parser acceptance

Actual OpenAI Node/Zod v4 helpers can advertise the output of a transform
as the wire type. Input-mode schemas fix that direction but can still
admit strings rejected by a semantic transform. [48 native helper/fixture
conditions and independent Draft 7 checks](pilots/schema-format/zod-wire/README.md)
distinguish those two mismatch directions, with actual mocked parse.

For a caller-side remediation, [separate an explicit raw wire schema from
domain conversion](pilots/schema-format/zod-wire/README.md#an-application-level-two-stage-pattern):
28 constrained native helper cases agree on 364 independent fixture probes;
a broad string contract still exposes 16 rejection gaps.

### Byte-read coverage and call budget

[Read-progress pilot](pilots/read-progress/README.md): independently approve a finite byte range, then distinguish useful overlap and pagination from duplicate/no-progress reads or 256 one-byte calls. Actual local file reads, no model calls, no generic loop-detector claim.

### A compressed output pointer needs immutable occurrence identity

[Gemini CLI #31092](https://github.com/google-gemini/gemini-cli/issues/31092)
describes overwritten tool output references after compression/resume. The
reporter has an upstream candidate; this is a separate CueTax experiment.

We independently execute the exact file-saving helper from
[the report's pinned revision](https://github.com/google-gemini/gemini-cli/blob/65067659da4db7a7f354379b7aa118b3cf2b749a/packages/core/src/utils/fileUtils.ts)
with native Node and filesystem operations, not a whole Gemini session.

| Synthetic writer sequence | Prior saved references correct | Immutable occurrence references correct |
| --- | ---: | ---: |
| Shared project counter | 1/3 | 3/3 |
| Session-scoped counter after resume | 2/3 | 3/3 |
| Tool-call IDs sanitizing to same name | 1/2 | 2/2 |

The [small reference module](pilots/tool-output-identity/reference.mjs)
uses a length-structured session/occurrence/tool/call identity, exclusive
creation and a separate original byte digest/length. Before consuming a
pointer, require the expected occurrence and matching bytes. It refuses
duplicate writes and detects later changed/missing content. Preserve the
receipt independently; never regenerate it from the received file. Use a
private, quiet directory, bounded payloads and unique occurrence IDs.
This is not a sandbox against concurrent hostile filesystem changes or a
durable crash-transaction store. An interrupted write cannot receive a
successful capture receipt. No provider calls or real user sessions.

See the [actual replay](pilots/tool-output-identity/replay.mjs) and
[recorded results](pilots/tool-output-identity/observed.json).

**Preview completeness:** [JSON-to-Markdown value coverage](pilots/markdown-value-coverage/README.md)
tests 128 native key-partition arrays with independent scalar markers. A
correct-looking table may omit values; exact key-set routing preserves
the markers in all tested controls.

[Explicit generic model identity](GENERIC-IDENTITY-RECEIPT.md): equal JSON schemas can conceal different class objects; retain one declared specialization across local consumers.
