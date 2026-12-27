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
