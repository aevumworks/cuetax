# Check conversation order across a Gemini tool continuation

[googleapis/python-genai #3613](https://github.com/googleapis/python-genai/issues/3613)
reports that a dictionary Content in the private `t_contents` transformer
can move ahead of pending parts. An additional **public request** boundary
is reproducible: `Models.generate_content` and `generate_content_stream`
can serialize the first request correctly, then regroup the same
original mixed contents before automatic function-calling (AFC)
sends the next request.

We capture the actual SDK's HTTP request JSON in a mock transport.
Three invented histories contain one or two dictionary Content turns,
including a history surrounded by typed Part objects. Equivalent typed
Content turns are the control. The actual Google GenAI Python 3.12.0
SDK with HTTPX2 2.18.2 is tested sync/async and streamed/plain.

| Path | First request matches | AFC continuation matches |
| --- | ---: | ---: |
| Dict Content + no AFC | 12/12 | n/a |
| Typed Content + no AFC | 12/12 | n/a |
| Dict Content + AFC | 12/12 | 0/12 |
| Typed Content + AFC | 12/12 | 12/12 |

48 SDK invocations, 72 mock HTTP requests and 24 pure local fictional
lookup calls (no external invocation). A local copy of the SDK with
the pending-parts flush inserted before appending dict Content yields
48/48 correct first requests and 24/24 correct continuations. It is
only a candidate for this matrix, not a claim of full compatibility.
The SDK recommends using Chat rather than direct Models AFC; this
experiment specifically observes the four Models public methods.
It does not claim that every API path or hosted model is affected.

```sh
python -m pip install google-genai==3.12.0 httpx2==2.18.2
python -B pilots/genai-context-order/replay.py
python -S -B -m unittest discover -s pilots/genai-context-order
```

[Recorded native observations](observed.json). The replay will expose
the actual request differences instead of inferring them from the final
response text. The mock host is fixture.invalid, with no credentials
or provider requests.

## Verify the captured requests locally, without an SDK

Author an approved contract independently of the candidate request:

```json
{"contents":[{"role":"user","parts":[{"text":"first"}]}],"append":[{"role":"model","parts":[{"functionCall":{"name":"lookup","args":{"x":1}}}]},{"role":"user","parts":[{"functionResponse":{"name":"lookup","response":{"ok":true}}}]}]}
```

Supply the recorded JSON request body for the first call and the
continuation, and the independently retained approved contract SHA-256:

```sh
python -S -B pilots/genai-context-order/context_receipt.py approved.json first-request.json continuation-request.json --require-contract-sha256 APPROVED_HEX
```

This checks only `contents`: exact turn/part order, explicit user/model
role, all nested JSON fields, scalar types and their values. JSON object
key order and string escape spelling are immaterial; numeric literal
spelling is preserved conservatively, including signed zero (it does not
claim semantic numeric equivalence). Duplicate members, missing contents,
invalid role/parts and oversized evidence are unavailable. The separately
approved appended turns are mandatory and independent of the candidate.
Exit 0 matches both requests, 1 differs, 2 invalid/unavailable. The report
shows the first differing turn index and counts, not contents or arguments.

A successful first request does not establish a successful subsequent
handoff. This is a read-only structural receipt for separately captured
trusted local request bodies, **not** proof of transport authenticity,
configuration equivalence, model reasoning, tool authorization, dispatch
or settlement. Use only fictional or explicitly authorized local files;
the command never contacts an API.

## Verify with a compact, independently pinned context witness

If the original approval contains long contextual data or tool results,
a separate reviewer may not need a second copy of that approval.
Compile it before the candidate request is assessed:

```sh
python -S -B pilots/genai-context-order/compact_receipt.py capture approved.json --require-approved-sha256 APPROVED_HEX --out context-witness.json
python -S -B pilots/genai-context-order/compact_receipt.py verify context-witness.json first-request.json continuation-request.json --require-contract-sha256 WITNESS_HEX
```

The original approval SHA-256 is checked before capture, and the output is
created exclusively (never overwritten). Retain the printed witness SHA-256
independently. The versioned witness binds each ordered turn by SHA-256
using an unambiguous typed canonical representation. It contains only
the approval hash and the two digest arrays, not an additional copy of
the source text or tool arguments. Numeric spellings, role/part order,
nested types and string values are preserved by the digest computation;
object key order and escape spelling are ignored. Verification needs only
the witness and the captured request bodies. The same report identifies
the first differing turn and count for each request.

In the native 24-continuation replay, compact and structural verdicts
agree exactly (including the 12 altered dictionary AFC histories).
A separate command-level test archives the original approval, checks an
unchanged request and a reordered request, refuses incorrect pins and
existing output, and preserves all inputs. It uses large fictional
multilingual context to verify that the witness is smaller than its source (measured 61,136 approved
bytes versus 300 witness bytes in this fixture; not reversible compression).

**A digest is not encryption or anonymization.** Low-entropy text may be
guessable, and the reviewer still needs the actual captured request
bodies. Share only authorized data. The witness is not proof of provenance,
an untrusted provider's request authenticity, or authorization to run a tool.

## Try without an SDK

From the repository root, run `python -S -B pilots/genai-context-order/try_context_chain.py`.
Five fictional request histories plus an invalid-pin control use the real
capture and verify commands, with the original approval physically moved
away from the review path. The executable trial needs Python 3.10+ only.
[Expected JSON](trial-observed.json), available via `--json`.

## Identify the first broken boundary over several tool rounds

A single continuation comparison does not check later tool rounds.
`chain_replay.py` runs a two-round AFC fixture through the actual SDK
3.12.0 and HTTPX2 2.18.2, with the same dictionary/typed Content controls,
sync/async and streamed/plain. Eight invocations produce 24 mock HTTP
requests and 16 pure fictional lookups. In the four dictionary histories
the first request matches, then both continuations differ; the first
altered boundary is `round1`. All four typed histories match all three
requests. A local flush candidate described earlier matches all eight
histories on this matrix too.

```sh
python -B pilots/genai-context-order/chain_replay.py
```

[Actual native observations](chain-observed.json). Removing the middle
captured request from the dictionary histories leaves it unverified;
the last request still differs and must not be dropped. The typed
controls likewise retain a missing-middle result even though the
initial and final requests are correct.

Use the dependency-free chain command for an independently approved
append-only sequence of named steps. The initial step's append is the
initial contents; each later step's append is the independently approved
new context. For example:

```json
{"steps":[{"id":"initial","append":[{"role":"user","parts":[{"text":"first"}]}]},{"id":"round1","append":[{"role":"model","parts":[{"text":"approved response"}]}]}]}
```

Capture the fixed step roster and compact hashes, then verify a separately
recorded observation file containing `{"requests":{"initial":{"contents":[...]}, "round1":{"contents":[...]}}}`.
Each body is the complete captured contents at that step. The observation's
mapping from request to step is admitted separately, not inferred from a
candidate request. No original approval needs to accompany the witness.

```sh
python -S -B pilots/genai-context-order/chain_receipt.py capture approved-chain.json --require-approved-sha256 APPROVAL_HEX --out chain-witness.json
python -S -B pilots/genai-context-order/chain_receipt.py verify chain-witness.json observations.json --require-contract-sha256 WITNESS_HEX
```

The command derives each expected cumulative turn-digest roster from the
pinned append-only steps, returns all explicit step outcomes plus the first
nonmatching step and each first differing turn. Exit 0 matches every step;
1 indicates differences; 2 indicates missing/invalid/unverified evidence.
Unknown step IDs or duplicate JSON keys are refused. Missing or unavailable
bodies remain unverified, while known differences remain in the report.
An unverified step takes precedence over differences in the overall exit.
Input is bounded to 64 steps, 512 cumulative turns and 512 KiB per JSON file.

This is a diagnostic for an explicitly admitted ordered append-only
history, not an assertion that all application histories should be
append-only. Summarization, truncation or a legitimate changed history
needs a separate approval. The witness is neither encryption nor proof
of request chronology, authorization, completeness, or tool settlement.

## Flat memory imports: order and depth limits interact

Gemini CLI [#31137](https://github.com/google-gemini/gemini-cli/issues/31137)
and [#31138](https://github.com/google-gemini/gemini-cli/pull/31138) address
reverse first-encounter order in flat memory imports. A different older
[depth-limit proposal #28976](https://github.com/google-gemini/gemini-cli/pull/28976)
addressed the missing recursion guard. The native calibration here tests
the interaction of these two small changes rather than duplicating either PR.

At exact source revision
[65067659](https://github.com/google-gemini/gemini-cli/tree/65067659da4db7a7f354379b7aa118b3cf2b749a),
three complete TypeScript files are hash-checked and compiled with Node's
type stripping. Real local synthetic Markdown fixtures are read by the
actual flat import function. No Gemini model, API, account, or user files.
Original output, a forward-order control, a forward-order-plus-depth
control, and an experimental shallower-visit control are compared.
The controls are minimal local transformations, not claims of exact
upstream PR revisions.

Consider a diamond graph: root imports deep, then shared. Deep imports
middle, middle imports shared, shared imports leaf. With maxDepth=3, the
first path to shared consumes all the depth allowance. A naive
"already visited" set then skips the later direct import, so leaf goes
missing despite being reachable at depth 2. Emission deduplication and
traversal state are different: the experimental control emits each file
once but re-explores a previously seen node only at a strictly shallower
depth, retaining ordinary code-region and path admission checks. The bound here
concerns emitted context membership, not the number of file reads or
filesystem permissions.

Across four graphs (two diamond orders, a cycle, a simple ordered list)
and five depth limits, 80 actual function invocations give the following
**reachable-set** results:

| Path | Exact bounded membership |
| --- | ---: |
| Original | 17/20 |
| Source order only | 17/20 |
| Source order + naive depth guard | 18/20 |
| Shallower revisit control | 20/20 |

The original also reverses the simple source order even when membership
matches. The independent Python receipt uses shortest-distance BFS,
not the candidate traversal. An optional independently approved exact
order can be required, without claiming which instruction a model
will obey. Its exhaustive test checks all 512 three-node directed
graphs at depth 0 through 3 (2,048 controls, including cycles).

```sh
node pilots/genai-context-order/flat_import_native.mjs /path/to/pinned/source/utils
python -S -B pilots/genai-context-order/flat_import_receipt.py approved.json observed.json --require-graph-sha256 PIN
python -S -B -m unittest discover -s pilots/genai-context-order -p test_flat_import_receipt.py
```

The contract contains `root`, `max_depth`, `edges` (document IDs to
declared import IDs), and `approved_order` (null for membership only,
or an independent exact order). The observation is an object containing
`order`, the structured observed document IDs. Do not derive the
approved graph from the observed output. Exit 0 match, 1 mismatch,
2 unavailable. It does not attest file bytes, access permissions or
model semantics, and does not authorize dispatch. [Recorded native
evidence](flat-import-observed.json). No new upstream issue or PR.

### Correct emitted context does not prove a bounded read workload

A second native replay instruments actual `fs/promises.readFile` calls
within the same synthetic fixture root, using Node's synchronized
built-in module exports. The supplied root is read before the scoped
measurement. The wrapper is restored afterwards. This counts observed
import read calls only, not every filesystem operation or elapsed time.

The prior shallower-revisit control can reread a shared document. It
can also read a child just before the recursion guard refuses emission.
Two separate experimental controls guard at the emitted boundary before
expanding children, then reuse the first observed text of each path
within this one fixed-content fixture.

| Actual native path | Correct membership (20 cases) | Scoped reads | Unique reads (sum per case) | Read IDs not emitted |
| --- | ---: | ---: | ---: | ---: |
| Original | 17 | 75 | 75 | 0 |
| Source order | 17 | 75 | 75 | 0 |
| Naive depth guard | 18 | 77 | 75 | 8 |
| Shallower revisit | 20 | 89 | 75 | 6 |
| Pre-expansion depth guard | 20 | 79 | 69 | 0 |
| Per-run first snapshot | 20 | 69 | 69 | 0 |

Both new controls preserve the exact 20 document-order sequences of the
shallower-revisit control. The native replay has 120 actual function
invocations; results are from the same four synthetic graphs and five
depths, not a production latency measurement. The cache is a first
snapshot within one immutable fixture, not a general solution for
mutating files or a guarantee of freshness. It does not bypass admission
checks or establish filesystem permissions.

The separate read receipt requires a pinned contract containing the
previous `graph` declaration, `max_reads` and `once_per_document` boolean.
The observation contains `order`, `reads` (ordered document IDs of observed
reads excluding the supplied root) and explicit `trace_complete:true`.
It checks bounded membership and the optional approved order, reports
missing, outside-reachability, non-emitted and redundant reads, and checks
the declared budget. Exit 0 match, 1 mismatch, 2 unavailable. The receipt
does not attest actual file content, source freshness, complete system
I/O, filesystem permissions or the provenance of an input observation.

```sh
node pilots/genai-context-order/flat_import_read_native.mjs /path/to/pinned/source/utils
python -S -B pilots/genai-context-order/flat_import_read_receipt.py approved.json observed.json --require-policy-sha256 PIN
python -S -B -m unittest discover -s pilots/genai-context-order -p test_flat_import_read_receipt.py
```

[Recorded native read observations](flat-import-read-observed.json).
No Gemini model or paid API is called; no change to upstream.

## Cross-library adapter acceptance

The separate [HandoffCut content-boundary adapter](https://github.com/aevumworks/handoffcut/blob/4fab937e7057c49cfb78ec3d2f33fe815b8cb83a/GEMINI-CONTENT-BOUNDARY.md)
converts explicit turn dictionaries using the public Content validator.
Unlike the earlier local SDK candidate patch, this adapter leaves the
SDK source unchanged. We tested its exact published source in this
existing public-request mock harness on actual SDK 3.11.1 and 3.12.0,
each with 24 invocations (36 captured request bodies): all 48 first
requests and all 24 automatic-tool continuations match the independent
approved context, including full nested tool payloads. No live requests.

```sh
curl -fsSL https://raw.githubusercontent.com/aevumworks/handoffcut/4fab937e7057c49cfb78ec3d2f33fe815b8cb83a/gemini_content_boundary.py -o adapter.py
python -B pilots/genai-context-order/handoffcut_adapter_replay.py adapter.py
```

The script checks the exact adapter SHA-256 before loading this source.
It changes only the test harness's input construction, not the SDK,
mock transport, or independent acceptance contract. Native captures:
`handoffcut-adapter-3111.json`, `handoffcut-adapter-3120.json`.
This is compatibility evidence for these mock fixtures, not a promise of
all API paths or a hosted-model result.
