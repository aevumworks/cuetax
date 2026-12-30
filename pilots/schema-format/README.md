# Format declaration is not evidence of format validation

[Draft 2020-12](https://json-schema.org/draft/2020-12/json-schema-validation)
separates annotation and assertion behavior. The
[jsonschema library documentation](https://python-jsonschema.readthedocs.io/en/v4.26.0/validate/)
also describes optional format-checker dependencies.

This optional local receipt checks the installed **jsonschema 4.26.0**
Draft202012 validator twice (default, then its native format checker),
reports declarations that have no registered checker, and traces actual
checker calls, string calls and caught format failures by name.

```sh
python -m pip install jsonschema==4.26.0
python -B pilots/schema-format/format_receipt.py schema.json instance.json --require-known-formats
```

Exit 0 means the checker-enabled validator accepts the instance (and all
declared format names are registered if the explicit gate is selected);
1 means rejected or unregistered name under that gate; 2 means the review
is unavailable. A registered format checker is not proof of a valid input,
a complete semantic check, or an exercised schema location. A format
failure inside a rejected anyOf branch may coexist with a valid instance.
An optional missing property can have zero calls; a format applied to a
nonstring can be a no-op. Repeated format names aggregate at name level,
not per declaration, and a checker call is not a claim of an assertion
affecting the ultimate result.

For safety this pilot accepts only trusted bounded UTF-8 JSON files
(1 MiB each, duplicate members and nonfinite constants rejected),
an explicit local subset of Draft 2020-12 schema keywords (depth 32,
10,000 schema nodes). References, custom vocabularies, regex patterns
and unknown schema keywords are unavailable; no schema retrieval, API
inference, or arbitrary remote resource access occurs. The output
contains counts and declared format names, not instance values.

## Native replay (two environments, same library)

```sh
python -B pilots/schema-format/replay.py base
python -m pip install rfc3339-validator==0.1.4 six==1.17.0
python -B pilots/schema-format/replay.py date-extra
```

Run the first command in a clean environment having only the core
jsonschema dependencies, then add the pinned date validator. The
[core result](observed-core.json) and [date-extra result](observed-date-extra.json)
record nine invented cases in each environment. With the same jsonschema
version the malformed date-time initially passes the checker-enabled
validation (no checker registered); after adding the one date dependency,
it fails. Invalid UUID fails in both checker-enabled runs but passes default
validation. The invented format and URI without a registered checker pass;
optional absent field has no calls; nonstring UUID and a fallback anyOf
branch show why registered or called does not imply effective rejection.
The native replay also verifies CLI fail-closed behavior for unknown
format registration, duplicate schema member and private-value omission.
This is an observational qualification tool, not a jsonschema defect claim.

## Turn a written acceptance rule into a counterexample gate

`probe_gate.py` accepts explicit user-defined positive/negative pairs. Each
pair must differ at exactly one existing JSON value selected by a JSON
Pointer (empty pointer means the whole instance). Other values and structure
must remain identical. Example schema:

```json
{"type":"object","properties":{"when":{"type":"string","format":"date-time"}},"required":["when"]}
```

Example probe array:

```json
[{"pointer":"/when","guard":"format","format":"date-time","positive":{"when":"2026-01-02T03:04:05Z"},"negative":{"when":"not-a-date"}}]
```

```sh
python -B pilots/schema-format/probe_gate.py schema.json probes.json
```

A passing format probe requires the positive example valid with and
without the checker, the negative valid by default yet rejected with the
checker, and an actual failure reported by the named registered checker.
A structural rejection of the negative example in default mode is
**confounded** for a format-specific probe, even if the checker also
fails. Set `guard: "structure"` (or `"either"`) and `format: null` for
the corresponding expected behavior. The gate refuses multi-value
changes, equal values, missing selected fields and invalid pointers.
Exit 0 means every supplied probe passed; 1 means a probe failed;
2 means the contract is unavailable. Instance values and pointers are
not printed. This proves observed fixture behavior only; the named
checker could execute at another schema location on the changed value,
so it is not formal causality, schema completeness, or general format
conformance.

Actual six-case [core](observed-probes-core.json) and
[date-extra](observed-probes-date-extra.json) controls: UUID and
structural tests pass, the date-specific negative only passes the
qualification gate after the optional date checker is present,
the user-defined `a@` negative remains accepted by the email checker
in both environments, a fallback anyOf branch stays valid, and a default
minLength failure is not credited as format enforcement. Five invalid
single-mutation contracts and CLI exit/redaction controls are checked.
The email example is a chosen acceptance policy, not an RFC conformance
claim. Replay using `python -B pilots/schema-format/probe_replay.py base`
and then `date-extra` after installing the same pinned extra.

## Accepted schema syntax does not establish the intended dialect

Use [dialect_receipt.py](dialect_receipt.py) to independently replay
approved positive and negative cases through the installed Draft 7
and Draft 2020-12 validation classes. A successful metaschema check
under both dialects is not proof the same keyword is active in both.
The documented semantics of
[Draft 7 references](https://json-schema.org/draft-07/json-schema-core),
[conditional dependencies](https://json-schema.org/understanding-json-schema/reference/conditionals),
and [array tuples](https://json-schema.org/understanding-json-schema/reference/array)
motivate these six deliberately small fixtures.

Actual jsonschema 4.26.0, [frozen 12-case observations](observed-dialects.json):

| Negative case | Draft 7 | 2020-12 |
| --- | --- | --- |
| String too long next to a local reference | accepts | rejects |
| Missing dependentRequired field | accepts | rejects |
| Wrong prefixItems element type | accepts | rejects |
| Unexpected unevaluatedProperties field | accepts | rejects |
| Missing legacy dependencies field | rejects | accepts |
| Ordinary required field absent | rejects | rejects |

Every schema passes the metaschema checks of both dialects as tested;
all six positive controls pass both. This is expected dialect semantics,
not a jsonschema bug, provider enforcement claim, or an implication that
a migration should blindly replace keywords. The receipt explicitly
selects dialect classes, removing only the root dialect declaration for
the comparison and separately reporting declaration compatibility.

```sh
python -m pip install jsonschema==4.26.0
python -B pilots/schema-format/dialect_replay.py
python -B pilots/schema-format/dialect_receipt.py schema.json cases.json --target 2020-12 --require-agreement
```

Approve cases independently as a JSON array of objects containing
`instance` and boolean `expected_valid`. Exit 0 requires the selected
target's outcomes to match and any explicit root declaration to match
the selected dialect. An absent declaration is reported as null; the
explicit `--target` is still required. Add `--require-agreement` to
require both dialects to validate the schema and agree on the supplied
cases. Exit 1 means target/optional agreement qualification failed;
2 means evidence unavailable. The report exposes verdicts and case
ordinals, not instance values or validation messages.

The trusted local pilot deliberately accepts a narrow bounded keyword
subset with at most 64 cases and 1 MiB per JSON input, rejects duplicate
members, foreign dialects, nested dialect declarations, resource IDs,
schema-valued legacy dependencies and chained or remote refs; references
may only point into a simple top-level definition. No format-checker
assertions, arbitrary custom vocabulary, network resolution, inference
calls or general equivalence proof are included. Twelve positive/negative
case observations, CLI exit checks, four refused scope controls and one
incompatible declaration control are replayed in CI with pinned dependencies.

## Generated schema, runtime coercion and value preservation

Pydantic 2.13.4 `TypeAdapter.json_schema()` emitted scalar schema for
five native types. We independently evaluated the same 20 invented JSON
texts per type using jsonschema 4.26.0 Draft 2020-12 and Pydantic's
actual lax and strict `validate_json` calls. No model calls, custom
validators, package-under-test imports or provider inference were involved.

| Type | Schema/lax disagreements | Schema/strict disagreements | Accepted strict values that changed |
| --- | ---: | ---: | ---: |
| Integer | 6 | 3 | 0 |
| Number (float) | 6 | 0 | 1 |
| Boolean | 9 | 0 | 0 |
| String | 0 | 0 | 0 |
| Nullable integer | 6 | 3 | 0 |

For example, lax integer accepts a quoted digit. Under
[JSON Schema's numeric semantics](https://json-schema.org/understanding-json-schema/reference/numeric),
`1.0` is an integer, but the strict native integer adapter rejects that
JSON representation. An integer `9007199254740993` passes the generated
number schema and strict float adapter but becomes `9007199254740992.0`.
Thus even equal validation verdicts and strict mode do not establish data
fidelity. These are expected scoped runtime observations, not defects.
The 100-case [frozen matrix](observed-coercion.json) is independently rerun
with both pinned libraries in CI.

```sh
python -m pip install pydantic==2.13.4 jsonschema==4.26.0
python -B pilots/schema-format/coercion_replay.py
python -B pilots/schema-format/coercion_checks.py
python -B pilots/schema-format/coercion_receipt.py cases.json --type number --target strict --require-agreement --require-value-preservation
```

For a user-selected acceptance policy, supply a JSON array of cases like
`[{"json":"9007199254740993","expected_valid":true}]`.
The inner JSON text retains the original representation. Exit 0 means
the selected runtime verdicts match expectations and optional gates
pass; 1 means mismatch; 2 means invalid or unavailable evidence.
Outputs contain only case ordinals, JSON kinds, boolean verdicts,
and the generated fixed schema, never raw instance values. Up to 64
bounded scalar or empty-container cases per call; no foreign schema,
custom validators, or arbitrary model classes. Value preservation here
uses the decoded host scalar, boolean distinct from numbers and an
exact Python numeric equality comparison; it does not preserve lexical
notation, signed zero, or arbitrary decimal precision and is not a
proof of overall schema equivalence.

## A valid object can become invalid or incomplete during handoff

The [object handoff receipt](object_handoff_receipt.py) constructs a native
Pydantic model from a limited declarative field inventory. It observes
validation of an actual raw JSON object, and separately checks the emitted
object against its generated schema and original decoded fields. This is
particularly relevant when tool results or agent handoffs are serialized
with omission flags; input validation alone is not a delivery contract.

A native matrix of 48 input/policy combinations (eight invented payloads,
three extra-field policies, lax and strict) yielded 31 accepted models
and 124 actual `model_dump(mode="json")` outputs. Of those outputs,
25 were rejected by the generated schema and 37 omitted at least one
explicit input field. A required nullable field with an explicit null
passes strict input validation yet disappears with `exclude_none=True`.
Explicitly supplied default values can disappear with `exclude_defaults`
even while the result remains schema-valid. With `extra="ignore"`,
an unexpected field passes input schema validation and is discarded;
`extra="allow"` preserves it in the tested control.

```sh
python -B pilots/schema-format/object_handoff_replay.py
python -B pilots/schema-format/object_handoff_checks.py
python -B pilots/schema-format/object_handoff_receipt.py fields.json cases.json --extra forbid --target strict --dump unset --require-schema --require-preservation --require-no-added
```

Example field declaration:
`{"id":{"type":"integer","required":true},"note":{"type":"nullable-string","required":true},"limit":{"type":"integer","default":10}}`.
Cases use the same explicit raw JSON and expected native-validity format
as the scalar receipt. The user chooses one dump policy (default, unset,
none, defaults). The optional schema gate requires schema acceptance of
both an accepted input and chosen output; preservation disallows missing
or changed supplied values; no-added additionally rejects introduced
fields. Exit 0/1/2 means matching, different, or unavailable respectively.
The other dump modes remain visible as diagnostic counts. Outputs do not
include keys, values, validation error details or model dumps. Only
bounded flat scalar objects, explicit simple field types and defaults are
supported. This is not a general model/schema equivalence proof or a
provider behavior claim. See the [native frozen matrix](observed-object-handoff.json).

## Actual OpenAI Python SDK: strict declaration versus local mock parsing

This native replay uses OpenAI Python SDK 3.76.1 and the public
`pydantic_function_tool` and `chat.completions.parse` methods. The SDK
produces a strict function tool with a required `limit` field, despite
the fixture Pydantic model's default. Every request is intercepted by
the actual httpx2 2.18.2 MockTransport, to a fictional invalid domain.
The nine invented tool-call responses deliberately include invalid
arguments to isolate the receiver-side local behavior. No network
request reaches a provider; there is no real credential, inference, paid call
or claim about what the live service can produce.

| Case set | Independent duplicate-aware input/schema guard | Typed helper local parse | Raw tool declaration local parse |
| --- | ---: | ---: | ---: |
| Nine injected responses accepted | 2 | 5 | 8 |

Both SDK paths emit identical strict tool-schema JSON on the wire in
all 18 mock calls. The typed path coerces a quoted integer and inserts
a missing declared-required default; the raw strict tool path returns
a JSON object even when a required field is absent or an extra field
is present. Both accept the invented duplicate-key argument, whereas
the independent raw guard rejects it before a hypothetical invocation.
The fully approved control and mathematical-integer 1.0 control
pass both the fixed schema guard and typed field-preservation check.
This is a deliberately adversarial **mocked-response control** for
local parser and tool execution boundary design, not a reported SDK
defect or a claim that the provider violates strict structured outputs.

```sh
python -m pip install openai==3.76.1 httpx2==2.18.2 pydantic==2.13.4 jsonschema==4.26.0
python -B pilots/schema-format/sdk_tool_replay.py
python -B pilots/schema-format/sdk_tool_checks.py
```

The fixture demonstrates a receiver-side sequence: check the exact
original argument text for duplicate keys and schema acceptance,
then independently compare the parsed result to the accepted values
before dispatch. Its guarded flat-scalar scope and fixed locally
generated schema are intentionally narrow; do not treat it as a
general authorization/security gateway. No fixture ever executes a tool.
The [frozen native receipt](observed-sdk-tool.json) records all verdicts
and mock request counts, with separate tests for clear controls and
the two parser modes.

## Use a receiver-side tool argument receipt without an SDK

The separate [tool_argument_gate.py](tool_argument_gate.py) command takes
an independently approved local JSON Schema, the exact original argument
JSON, and optionally the JSON emitted by the receiver before dispatch.
It requires a root object, rejects duplicate members at any depth,
validates the raw and parsed objects independently, and compares all
keys, array positions and exact decimal numeric values. It never calls
a model, imports a tool implementation or invokes a tool.

```sh
python -B pilots/schema-format/tool_argument_gate.py approved-schema.json arguments.json --parsed parsed.json
# Optionally pin exact previously approved schema bytes:
python -B pilots/schema-format/tool_argument_gate.py approved-schema.json arguments.json --require-schema-sha256 APPROVED_SHA256
```

Exit 0 means all requested checks match; 1 means malformed or nonmatching
arguments/parsed output or schema hash; 2 means schema/invocation evidence
unavailable. The JSON reports a schema hash and counts only, not names,
values, paths or error text. Raw input and parser output are never
modified. Numeric equality uses exact bounded Decimal/integer comparison
on JSON text, not Python float conversion; lexical forms and signed zero
are intentionally not preserved. Unknown fields are governed by the
approved schema, but a supplied parsed output may not silently add, omit
or change them. A passing receipt does not authorize any action.

The trusted schema subset includes bounded objects, arrays, basic scalar
constraints, short lists of alternatives and simple nonrecursive root
`$defs` references. Foreign dialects, unknown keywords (including regex
and format assertions), resource IDs, chained references or remote refs
are unavailable. Registry lookup cannot fetch resources. Inputs are
limited to 64 KiB and 4,096 nodes, depth 24, finite numeric tokens of at
most 160 characters and decimal exponent magnitude up to 1,000.
This narrow exact-value receipt is not a complete schema validator,
security sandbox, or formal ground truth for every tool.

Actual native tests include a generated nested Pydantic schema, loss of
a 53-bit-boundary integer, altered long decimal, duplicate nested keys,
array order and exact decimal minimum. Running the new independent gate
inside the same 18 actual OpenAI SDK mock calls preserves their earlier
observations: only two of nine cases per parser pass before hypothetical
dispatch. The SDK and provider are not modified.

## Pin the actual reference registry, not only the root schema

A tool schema can keep identical root bytes and still validate
differently when the locally resolved resource changes. Native
jsonschema 4.26.0 / referencing 0.37.0 controlled experiment:
the root's direct property reference is the same fictional HTTPS URI,
the input is the same integer, and the registry resource changes from
integer to string. The first accepts and the second rejects with
exactly the same root SHA-256. No URL is accessed.

The [local registry receipt](registry_receipt.py) takes two separately
approved raw hashes, one for the root schema and another for a JSON
map of literal resource URIs to schemas. The root must be an object
with direct top-level property references to the exact map, each
reference having no siblings. The map must contain every and only
referenced URI. The existing bounded Draft 2020-12 receiver schema
guard validates a temporary local expansion; actual argument
validation uses the **unchanged root** and the native explicit
`referencing.Registry`. No retrieval callback is configured. Other
external references, nested/chained references, $id, nested dialects,
formats and unsupported keywords are refused (not silently ignored).

```sh
python -B pilots/schema-format/registry_receipt.py root.json registry.json arguments.json \
  --require-root-sha256 ROOT_HASH --require-registry-sha256 REGISTRY_HASH
```

Example registry JSON: `{"https://fixture.invalid/argument":{"type":"integer"}}`.
The corresponding root property is `{"$ref":"https://fixture.invalid/argument"}`.
The URI is an identifier for admitted local bytes, not a network
location to fetch. Exit 0: valid under both verified pins; 1: invalid
argument; 2: missing, changed or unsupported evidence. The report
contains hashes and verdict only, no raw arguments, and **never
authorizes dispatch**. Pins require independent upstream trust.
This is a closed, bounded direct-reference subset, not arbitrary
JSON Schema registry crawling or proof of provider behavior.

```sh
python -B pilots/schema-format/registry_replay.py
```

Five actual CLI controls: approved integer resource passes 0,
replaced bytes under original pin unavailable 2, independently
approved string resource rejects the integer 1, missing resource 2,
chained resource 2. [Recorded native results](observed-registry.json).

## Do not silently choose a winner when local registries overlap

Two independently sourced local maps can assign different schemas
to the same resource URI. With actual referencing 0.37.0,
`Registry.combine` of the fictional integer and string maps changes
the winner with merge order: A then B rejects the integer, B then A
accepts. The unchanged root and input receive a different result.
This is an intentional native combination behavior, not a defect
claim. It matters when multiple agents or tool packages contribute
resource definitions to the same receiver.

[Registry composition receipt](registry_compose.py) requires one
independent SHA-256 per admitted local resource map and rejects
incompatible content for any repeated URI, rather than choose a
precedence rule. It accepts identical canonical resource values
even if object member order/whitespace differ. This is a conservative
exact representation comparison, not arbitrary schema semantic
equivalence. Numeric values never become binary float; differing
exact decimals conflict even at large magnitudes. The derived
registry is deterministically sorted and written to a new exclusive
file, with its own SHA-256. Up to 16 maps / 32 distinct resources
and a 64 KiB derived file; the same supported no-ref resource
subset as above. No retrieval, network, dispatch, or automatic
approval of the resource sources.

```sh
python -B pilots/schema-format/registry_compose.py \
  --part a.json --require-part-sha256 A_HASH \
  --part b.json --require-part-sha256 B_HASH --out combined.json
```

Exit 0: deterministic new registry, 1: conflicting URI and no output,
2: unavailable, invalid or wrong pin. An existing destination stays
unchanged. The receiver still uses a separately pinned root/schema
and the derived registry pin to validate the actual argument.

The native replay tests both conflicting orders (each refused), two
input orders with identical and disjoint resources (byte-identical
derived registry), an exact decimal `9007199254740993.125` that would
be rounded in binary float, a different adjacent decimal conflict,
unsupported nested ref, wrong pin, existing destination, and the
actual receiver CLI using the derived resource map. Results are all
fictional local inputs. [Recorded outcomes](observed-registry-compose.json).

```sh
python -B pilots/schema-format/registry_compose_replay.py
```

## Schema validity still does not prove parsed handoff fidelity

Even with the exact same independently pinned root and registry,
Node's native JSON.parse followed by JSON.stringify changes valid
integer and decimal arguments outside binary64 precision. In four
local trials, both the original argument and the receiver output
passed the same referenced schema. Three nevertheless lost one or
two numeric values. The optional receiver observation detects this:

```sh
python -B pilots/schema-format/registry_receipt.py root.json registry.json raw.json \
  --require-root-sha256 ROOT_HASH --require-registry-sha256 REGISTRY_HASH \
  --parsed actual-receiver-output.json
```

With --parsed, both objects must validate and every JSON value must
match exactly (object order and equivalent numeric representations
are irrelevant). Exit 1 indicates a schema or value mismatch; exit
2 indicates unavailable or malformed evidence. A valid receipt does
not establish that the observed output was genuinely used by the
receiver, and does not authorize execution. Capture the actual
pre-dispatch object, not an independently reconstructed guess.
The checker never evaluates an action or contacts an API.

```sh
python -B pilots/schema-format/registry_handoff_replay.py
```

Requires Node 24 and the pinned Python jsonschema/referencing
packages used by native CI. The replay invokes the real Node parser
and the receiver CLI separately: 4 raw-only passes, 4 both-valid
cases, 3 exact-value drifts refused, 3 invalid/malformed controls,
and a wrong registry pin refused. [Recorded native evidence](observed-registry-handoff.json).

### Try the complete local registry handoff

With Python 3.12, jsonschema 4.26.0, referencing 0.37.0 and Node 24
already installed, run:

```sh
python -B pilots/schema-format/try_registry_handoff.py
```

The trial creates two fictional independently reviewed resource
maps and an explicit root in a temporary directory. It runs the
real composition CLI, refuses conflicting packages, altered input
under an old pin, and an existing output. It checks the derived
registry is identical for reversed input order. Then the real
Node parser produces an exact and a rounded receiver object; both
pass schema validation but only the exact handoff passes review.
No model, API, dispatch, existing project data, or permanent output
is involved. The fixture pins simulate independent approval; a real
deployment needs trusted pins from its own review process.
[Machine-readable outcomes](observed-registry-trial.json).

## Gemini reference siblings: preserving annotations is not enough

[python-genai #3618](https://github.com/googleapis/python-genai/issues/3618)
describes lost use-site annotations during `Schema.from_json_schema`.
Our independent SDK 3.12.0 conversion uses the actual lower-case
JSONSchema type enum and Draft 2020-12 validation. The native
converter drops description/title/default at a reference use.
Simply overlaying every sibling onto its target can introduce a
different error: assertions are conjunctive, not precedence rules.

Across four fictional string-reference cases, 36 bounded instance
probes compare the original Draft 2020-12 schema to the actual
SDK output (using a narrow observed object/string Type enum mapping).
Tighter minimum/maximum siblings are lost by the original converter,
giving four mismatches. Looser siblings wrongly override tighter target
bounds in a blind merge, also giving four mismatches. Intersecting
the supported lengths and explicitly choosing the use-site annotation
when flattening gives zero mismatches in these probes and retains both
distinct descriptions of a shared definition. This is local validation,
not Gemini service enforcement or a claim of full schema equivalence.

```sh
python -B pilots/schema-format/genai_ref_normalize.py approved-schema.json --require-source-sha256 HEX --out normalized-schema.json
```

Requires jsonschema 4.26.0. Supports a closed object root with direct
property references to simple string definitions containing only
minLength/maxLength and string description/title/default annotations.
Uses the tightest lower/upper bounds and refuses an impossible
intersection rather than pretend it can represent it. Use-site
annotation precedence is explicit (a projection policy, not a general
JSON Schema annotation-collection algorithm). Unsupported assertions,
external or chained references, unused definitions and unknown
dialects are rejected. Source pin independently required, output
exclusive, no model calls or dispatch. It does not mutate the SDK.
Inspect the result against your intended provider dialect separately.

```sh
python -B pilots/schema-format/genai_ref_native_replay.py
```

Requires google-genai 3.12.0 and jsonschema 4.26.0 with their pinned
native dependencies. [Recorded outcomes](observed-genai-ref.json).

### Check the actual serialized request, not just the Schema object

The previous experiment checks native conversion. A separate mock
transport intercepts 24 actual Google GenAI SDK 3.12.0
`models.generate_content` requests (sync/async).
For this exact supported string-reference subset:

- Legacy `response_schema` built by the original converter loses
  use-site annotations in all four cases and effective assertions
  in the two tighter-sibling cases.
- Legacy `response_schema` after qualified intersection preserves
  the chosen annotations and the tested local assertion outcomes.
- Direct `response_json_schema` preserves the original raw
  reference and siblings on the wire in all four cases.

The last path may avoid legacy conversion when the intended API
supports raw JSON schema. This experiment is serialization evidence
only, not a statement that a remote service accepts or enforces
every JSON Schema keyword. The observed legacy payload uses
uppercase type names and snake_case bounds; the local checker maps
only those observed fields to a narrow validation projection.

```sh
python -B pilots/schema-format/genai_ref_wire_receipt.py approved-schema.json captured-request.json --require-approved-sha256 HEX
```

The verifier needs an independently approved source in the same
closed direct-string-reference subset. It accepts either an exact
raw JSON schema declaration or the approved normalized legacy
projection, and refuses ambiguous dual-path declarations, missing
path or wrong MIME. It reports field-difference counts and hashes,
not raw values. It does not authorize dispatch, inspect credentials,
or establish which request was actually sent by a live service.
Exit 0 match, 1 mismatch, 2 unsupported or unavailable evidence.

```sh
python -B pilots/schema-format/genai_ref_wire_replay.py
```

[Actual offline wire outcomes](observed-genai-ref-wire.json):
four original legacy receipts reject, four normalized legacy and
four direct raw declarations match; sync/async agree. Local
assertion mismatch counts are 4, 0 and 0 respectively across the
bounded probe cases. Four invalid/pin controls refuse.

### Retain a schema-only compact observation, not a large prompt

Capture an independently approved, bounded schema and verify an
observed response-schema projection with separately pinned evidence:

```sh
python -B pilots/schema-format/genai_ref_wire_contract.py capture approved.json --require-source-sha256 HEX --out contract.json
python -B pilots/schema-format/genai_ref_wire_contract.py observe selected-config.json --out observation.json
python -B pilots/schema-format/genai_ref_wire_contract.py verify contract.json observation.json --require-contract-sha256 HEX
```

`selected-config.json` contains only the actual observed
`responseMimeType` and exactly one of `responseSchema` or
`responseJsonSchema` from the SDK's generation config, not the full
request. A trusted transport observer must make this selection.
The observer refuses additional fields rather than retaining prompts
or credentials; the compact observation contains only the path and
a canonical schema digest. The approval contains both permitted
declaration digests and the independently approved source hash.
These hashes are not encryption, authentication, or evidence of
the actual live request or model enforcement.

With multiple properties, SDK 3.12.0 also emits a legacy
`property_ordering` declaration. This reference normalizer's explicit
policy is lexically sorted property keys in the flattened source.
The legacy receipt checks that corresponding order, including presence,
instead of dropping the observed extra declaration. This is a delivery
policy, not an assertion of unordered JSON Schema object semantics.
A direct raw JSON schema must preserve its independently approved
value tree; it does not establish an output ordering policy.

```sh
python -B pilots/schema-format/genai_ref_contract_replay.py
```

Eight actual sync/async mock requests include 128,000 bytes of
fictional prompt content and a 32-property, 31,218-byte schema.
The schema-only approval is 321 bytes and observations 161–165
bytes. The qualified legacy and original raw JSON paths match;
the unqualified legacy and an actual reversed property ordering
are rejected. Direct and compact receipts agree in all four cases.
Wrong pin, extra context and existing output are refused. No live
service interaction. [Recorded results](observed-genai-ref-contract.json).

### Explicit object-reference annotations from Pydantic

The existing direct-string normalization/qualification is deliberately
narrow. [python-genai #3618](https://github.com/googleapis/python-genai/issues/3618)
reports a related real object-reference use. Pydantic 2.14.4 generates
two references to a shared address model with distinct descriptions,
titles and object defaults. In six actual mock SDK calls (3.12.0,
sync/async), legacy conversion loses four use annotations and changes
two; raw JSON transport preserves all six. Explicitly expanding this
particular assertion-free use site also preserves all six, but that is
a fixture control, not a general reference-normalization strategy.

```sh
python -B pilots/schema-format/genai_ref_object_replay.py
python -S -B pilots/schema-format/genai_ref_annotation_review.py approved.json selected-config.json --require-approved-sha256 HEX
```

The standalone review accepts only the schema-only configuration and
explicit annotations on direct local references to object definitions.
It reports property names and missing/changed annotation names, not
annotation values. Swapping two object defaults is detected. Floating
numbers, duplicates, excessive input/tree depth, missing paths and wrong
source pins are refused. Exit 0 means the selected use annotations
match, 1 means a mismatch, 2 means unavailable evidence. It deliberately
does not verify assertions, other annotations, output validation,
remote resolution, or provider enforcement. No live API call.

### Reference siblings can also change the allowed values

Annotation retention alone is insufficient. The direct-local-reference
fixture declares an integer maximum in the shared definition and
another maximum at its use site. Under Draft 2020-12, both constraints
apply: the effective upper bound is the smaller of the two.

Actual Google GenAI 3.12.0 and exact public source
`bbd1aae3a03a89c1aa1e3aaf3db0f2d30a68cf1e` each make eight intercepted
requests covering four pairs of limits (10/10, 10/20, 20/10, 20/20).
The actual direct JSON wire route preserves all 20 independent schema
probe verdicts. Legacy conversion discards the use-site maximum:
with shared 20 and local 10 it admits 11 and 20, which the source refuses.
A hypothetical overwrite strategy has the opposite problem when shared
10 and local 20. This is why retaining annotations by replacing every
reference sibling does not generally preserve assertion semantics.

```sh
python -B pilots/schema-format/genai_ref_maximum_replay.py
python -S -B pilots/schema-format/genai_ref_maximum_review.py approved.json selected-config.json --require-approved-sha256 HEX
```

The dependency-free receipt is limited to an explicit object schema with
required integer properties referencing direct local integer definitions,
each with a bounded integer maximum at definition and use. It compares
the independently approved effective maxima with the actual selected
raw or legacy schema-only config. It reports weakened/strengthened
property names, not content or request data. Other schema shapes,
assertions, remote or chained references and ambiguous configs are refused.
This is a narrow static assertion projection check, not whole-schema
equivalence, model validation, or a general reference normalizer.
No provider request is made.

## A valid request can serialize the previous schema after an alias mutation

The [existing OpenAI Python issue #4310](https://github.com/openai/openai-python/issues/4310)
describes alias leakage during direct construction; a community
contributor already proposed a fix and another reproduced direct versus
union construction. Here the independent evidence is the actual next
HTTP request boundary across two Pydantic versions, not a new upstream
issue, patch, or provider behavior claim.

Use the actual OpenAI 3.76.1 ResponseFormatTextJSONSchemaConfig. A
fictional schema's `count` property starts as integer; the model field
is then explicitly updated to string. Both old and new configurations
are valid JSON objects. The existing duplicate-aware tool argument
gate compares the independently intended full configuration to the
raw local JSON and the captured next `responses.create` request format
built from the documented `to_dict()` representation. All requests
terminate on a local mock transport before reaching a provider.

| Construction / explicit mutation path | Pydantic 1.10.26 | Pydantic 2.14.4 |
| --- | --- | --- |
| direct construct_type | unique JSON, old integer on wire | duplicate JSON, old integer on wire |
| direct construct | unique JSON, old integer on wire | duplicate JSON, old integer on wire |
| direct construct + deep copy/update | unique JSON, old integer on wire | duplicate JSON, old integer on wire |
| Optional[Format] construct_type | updated string on wire | updated string on wire |
| validation of original wire object | updated string on wire | updated string on wire |
| validation + deep copy/update | updated string on wire | updated string on wire |

In all twelve cases the in-memory model field contains the intended
new schema, and all actual emitted HTTP format objects pass the
independent shape schema. Six nevertheless transmit the old field
type. In the Pydantic v1 direct cases, even duplicate-key rejection
alone would miss the stale value. The gate rejects all six and accepts
all six exact controls. A deep copy cannot repair an already retained
alias extra. Use normal validation of a newly constructed explicit
wire input when it is appropriate, retain the independently intended
wire fields, and compare the actual output before dispatch.
This does not imply every SDK response path is affected.

```sh
python -m pip install openai==3.76.1 httpx2==2.18.2 jsonschema==4.26.0 pydantic==1.10.26
python -B pilots/schema-format/sdk_alias_mutation_replay.py
# Repeat in a separate environment with pydantic==2.14.4.
```

[Observed v1](observed-sdk-alias-v1.json) ·
[Observed v2](observed-sdk-alias-v2.json).
Only fictional model IDs, configuration and mock HTTP are used.

## A valid strict-schema request can reject explicitly approved nulls

The existing [OpenAI Python issue #4576](https://github.com/openai/openai-python/issues/4576)
reports nullable fields losing their null branch with Pydantic v1. This
is an independent consumer-side semantic probe, not a new upstream fix.
An actual OpenAI 3.76.1 `responses.parse` request with the same authored
model is captured on a fictional local MockTransport. The request stops
there, before any provider response. The typed model accepts explicit
null in each declared nullable field; the emitted schema can differ.

| Native Pydantic version | Local captured-schema verdicts matching 14 independent cases |
| --- | ---: |
| 1.10.26 | 7/14 |
| 2.14.4 | 14/14 |

The independent cases specify eight valid object instances (ordinary
values, explicit nulls at nullable scalar, array, array item, child
and nested-label positions, or all null) and six distinct invalid
instances (missing required field, wrong value types, extra field).
In v1 all seven valid null-containing controls were rejected locally
by the captured schema; both versions reject all six invalid controls.
This compares the explicitly approved strict response contract, not
every permissive default of model validation. No provider enforcement
or general version compatibility claim.

### Independently qualify an approved finite roster

Save the actual captured root JSON schema, not a declaration copied
from the intended model. Separately write a positive/negative probe
roster, with explicit expected booleans and object instances, and
retain its SHA-256 before comparing the wire schema.

```sh
python -m pip install jsonschema==4.26.0
python -B pilots/schema-format/schema_semantic_probe_receipt.py captured-schema.json pilots/schema-format/nullable-probes.json --require-probe-sha256 e450813cb9981a86b4ef7332d7fae2624268c15da74902c42e7d39a7c555c17d
```

The included probe file is for the fictional model in this study only.
The receipt requires at least one positive and one negative case, up to
64 unique object probes, strict bounded JSON, an exact approved roster
pin, and the existing offline exact validator's restricted local schema
subset. It recognizes the observed legacy root `definitions` spelling,
projecting only simple bare local references into `$defs`. Mixed dialects,
reference siblings, chained/recursive, remote or missing references and
unknown schema keywords are refused rather than fetched or inferred.
That is not a general Draft-07-to-2020 translation. The receipt reports
case indices and verdicts, source digests and match counts without probe
values. Finite matching probes are not proof of full schema equivalence,
provider acceptance or dispatch authorization. Exit 0 matches the roster,
1 differs, 2 invalid/unavailable.

Reproduce the actual wire experiment in separate environments:

```sh
python -m pip install openai==3.76.1 httpx2==2.18.2 jsonschema==4.26.0 pydantic==1.10.26
python -B pilots/schema-format/sdk_nullable_semantic_replay.py
python -B pilots/schema-format/schema_semantic_probe_checks.py
# Repeat with pydantic==2.14.4 in a separate environment.
```

[Native v1 receipt](observed-sdk-nullable-v1.json) ·
[Native v2 receipt](observed-sdk-nullable-v2.json).

### Check the actual request without manually extracting its schema

Use a locally retained, authorized request **body** (not headers or
credentials). Supply the observed API envelope explicitly. The gate
selects `text.format.schema` for Responses or
`response_format.json_schema.schema` for Chat Completions, and requires
an explicit JSON schema format with `strict: true`. It rejects the other
envelope, both simultaneously, duplicate JSON members, absent or
nonboolean strict declarations and unsupported schema references.

```sh
python -B pilots/schema-format/schema_semantic_probe_receipt.py captured-body.json pilots/schema-format/nullable-probes.json --require-probe-sha256 e450813cb9981a86b4ef7332d7fae2624268c15da74902c42e7d39a7c555c17d --request-kind responses
# Or use --request-kind chat for a Chat Completions request body.
```

No request is sent. The receipt includes the full captured body digest
and selected request kind, not raw body values or a reserialized schema
hash; parsed numbers are retained by the existing exact validator.
The original schema-file mode remains unchanged. This does not validate
the endpoint URL, routing, message content, full request, or provider
execution. The caller chooses its independently observed API kind.

The native `sdk_nullable_semantic_replay.py --wire` mode captures actual
`responses.parse` and `chat.completions.parse` HTTP request bodies. In
both API envelopes the fictional v1 schema matches 7/14 independent
probes and v2 matches 14/14. Both calls stop at local mock HTTP 400.
[Native wire receipts v1](observed-sdk-nullable-wire-v1.json) and
[v2](observed-sdk-nullable-wire-v2.json).
