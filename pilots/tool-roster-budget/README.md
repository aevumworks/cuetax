# Count the declarations, not tool wrappers

[Gemini CLI issue #24246](https://github.com/google-gemini/gemini-cli/issues/24246)
reports request failures with large tool catalogs. A fix is already
discussed there; this is an independent preflight experiment, not a
duplicate upstream fix. A declaration limit is an independently
specified local policy, not a claim that every provider/model has
the same limit.

Actual Google GenAI SDK 3.12.0 and HTTPX2 2.18.2, with automatic function
calling disabled, send each fictional request to a mock transport.
The local policy is 128 declarations. The SDK combines even 129 separate
input function wrappers into one ordinary output wrapper.

| Case | Input wrappers | Actual wire wrappers | Actual declarations | Receipt |
| --- | ---: | ---: | ---: | --- |
| 127 of 128 approved | 1 | 1 | 127 | different roster |
| exact 128 | 1 | 1 | 128 | match |
| packed 129 | 1 | 1 | 129 | over budget |
| separate 129 | 129 | 1 | 129 | over budget |
| packed 400 | 1 | 1 | 400 | over budget |
| 128 distinct names, 129 declarations | 1 | 1 | 129 | duplicate and over budget |
| naive first 128 optional tools | 1 | 1 | 128 | three required tools missing |
| mandatory group plan | 1 | 1 | 128 | match |

All sixteen synchronous/asynchronous mock calls preserve these counts.
The mock does not reproduce a provider-side error, test model choice,
or call a real API. Wrapper count and distinct-name count are not
substitutes for actual declaration count.

## Independently define mandatory atomic groups

```json
{"max_declarations":4,"groups":[
  {"required":false,"names":["optional_a","optional_b","optional_c"]},
  {"required":false,"names":["optional_x","optional_y"]},
  {"required":true,"names":["read","verify"]}
]}
```

The planner reserves every mandatory group first and admits whole
optional groups in explicit caller-provided priority order when they
fit. It preserves original catalog order in the selected names.
This is deterministic first-fit, not an optimal semantic retriever.
An oversized mandatory set or ambiguous duplicate catalog is
unavailable rather than silently truncated.

```sh
python -S -B pilots/tool-roster-budget/receipt.py approved.json --require-contract-sha256 APPROVED_SHA256
python -S -B pilots/tool-roster-budget/receipt.py approved.json raw-captured-request.json --require-contract-sha256 APPROVED_SHA256
python -S -B -m unittest discover -s pilots/tool-roster-budget -v
python -m pip install google-genai==3.12.0 httpx2==2.18.2
python -B pilots/tool-roster-budget/native_replay.py
```

The receipt counts actual declarations and compares exact ordered
function names to the independent pinned plan. It does not authorize
any tool or request. Only explicit ordinary
`tools[].functionDeclarations[]` wrappers are supported; mixed
built-ins are unavailable. It does not validate callable schemas,
properties, costs, or tool execution. No names or tool content are
printed in the comparison receipt; the explicit plan prints selected
names for caller use. [Observed cases](observed.json).

## What the priority rule optimizes

The declared rule prioritizes earlier groups, not maximum utilization.
An independent exhaustive subset oracle enumerates every possible
admission set for four groups of sizes 1–4, every mandatory flag
combination and caps 1–12. Across 49,152 contracts:

- 16,619 infeasible mandatory sets are refused.
- All 32,533 feasible cases exactly match the lexicographically
  highest feasible inclusion vector in caller priority order.
- In 3,354 feasible cases, this priority rule uses fewer declaration
  slots than the maximum-utilization subset. For sizes 1,1,1,2
  with cap 4, it takes the first three groups (3 slots); replacing
  an earlier group with the last one would fill 4 slots but would
  violate the declared priority preference.

This is a bounded exhaustive regression, not a semantic retrieval
quality claim or a universal runtime-performance result. The oracle
does not use the planner's greedy recurrence.

```sh
python -S -B pilots/tool-roster-budget/priority_exhaustive.py
python -O -S -B pilots/tool-roster-budget/priority_exhaustive.py
```

[Observed exact counts](priority-observed.json).

## A matching roster still does not prove matching tool payloads

The selected tool names and count are unchanged in fourteen additional
actual sync/async mock requests (seven paired cases). The independent
approved declaration list binds every selected name to its full wire
description, parameter and response declaration, rather than relying
on the roster alone.

| Actual wire control | Name roster | Full declaration receipt |
| --- | --- | --- |
| Exact approved declarations | match | match |
| Separate wrappers merged by SDK | match | match |
| Two parameter schemas swapped | match | different |
| Description changed | match | different |
| Legacy typed schema instead of raw JSON schema | match | different |
| Response schema removed | match | different |
| Adjacent integer constraint 9007199254740993 → 9007199254740992 | match | different |

This is an exact structural comparison of the actual SDK's raw wire
representation, not a claim that two different schema representations
have different model semantics. Numeric comparison uses bounded exact
integer/decimal parsing without floating-point collapse, preserves
array order and ignores object member order. Numeric JSON integer and
decimal types remain distinct. Duplicate decoded members anywhere in
the captured JSON are unavailable. All tool fields participate, even
fields outside description/parameters/response; differences are
reported as counts rather than tool names or contents.

Independently retain both the roster contract and the exact selected
wire declaration array (in selected order). For the SDK tested here,
the captured raw keys include `parameters_json_schema` and
`response_json_schema`; the receipt does not translate key names
across providers or infer defaults.

```sh
python -S -B pilots/tool-roster-budget/declaration_receipt.py roster.json approved-declarations.json captured.json \
  --require-roster-sha256 ROSTER_PIN --require-declaration-sha256 DECLARATION_PIN
python -B pilots/tool-roster-budget/declaration_replay.py
```

[Native observations](declaration-observed.json). A matching receipt
does not authorize dispatch or verify callable behavior.
