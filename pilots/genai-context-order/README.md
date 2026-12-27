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
