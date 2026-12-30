# Review exact numeric function schema replay

[OpenAI Go #1484](https://github.com/openai/openai-go/issues/1484)
reports large integer enum values changing when typed configuration-update
input is replayed. The author already proposes a fix, so this is
independent caller-side evidence, not a duplicate upstream patch.

We compiled the actual stable `responses.ResponseInputParam` and beta
`openai.BetaResponseInputParam` types at upstream commit
[36dd009](https://github.com/openai/openai-go/tree/36dd009932145c08117fae82661ae777d6e5bd9f)
with Go 1.26.0. The program uses only local JSON decoding and encoding:
no request, credentials, AI call or server. Across 280 invented numeric
tokens (signed integer boundaries, decimals, exponents):

| Actual serialized input route | Exact matches | Changed | Unavailable |
|---|---:|---:|---:|
| Stable typed decode/encode | 58 | 221 | 1 |
| Beta typed decode/encode | 58 | 221 | 1 |
| Restore `json.Number` values after typed decode, stable | 0 | 280 | 0 |
| Restore `json.Number` values after typed decode, beta | 0 | 280 | 0 |
| Reassign exact schema as `json.RawMessage`, stable | 280 | 0 | 0 |
| Reassign exact schema as `json.RawMessage`, beta | 280 | 0 | 0 |
| Standard-library UseNumber control | 280 | 0 | 0 |

For example, 9007199254740993 becomes 9007199254740992 by default.
Assigning the exact `json.Number` into the generated parameter field
produces a **string**, even for small numbers. In the tested shape,
assigning `json.RawMessage` containing archived exact schema bytes to
that same field keeps the original number. One out-of-range exponent
(1e309) could not be marshaled by the default typed routes. This only
tests the recorded local serialization and the declared selected
schema: it does not prove that a live service accepts a schema or
that arbitrary typed histories are preserved.

## Independently pin the intended schema

The existing duplicate-aware exact decimal reader and comparison
primitives select one item ID, an explicit add or replace operation,
and one function name. The approved parameters object is independent
from the received capture. Exact numeric values, types, properties
and arrays must match; JSON member order and numeric lexical notation
are not compared. A repeated or missing identity is unavailable.
Absent and explicit null parameters do not match an object. This is
a selected-declaration check, not full history identity, schema
validity or permission to dispatch.

Install the existing local validator dependency in an isolated environment:

```sh
python -m pip install jsonschema==4.26.0
PIN=50da77399a1ffb8a911e76d1c99fa6f3d266fbe27023c732a88dc6a10a9d5bd7
python -B pilots/schema-format/go_config_schema_review.py examples/go-config-schema-plan.json examples/go-config-schema-typed.json --require-plan-sha256 "$PIN"
python -B pilots/schema-format/go_config_schema_review.py examples/go-config-schema-plan.json examples/go-config-schema-number.json --require-plan-sha256 "$PIN"
python -B pilots/schema-format/go_config_schema_review.py examples/go-config-schema-plan.json examples/go-config-schema-raw.json --require-plan-sha256 "$PIN"
```

The actual typed and Number-restored examples exit 1; RawMessage
example exits 0. Exit 2 indicates unavailable or ambiguous evidence.

## Native reproduction

From a fresh copy of the pinned upstream Go SDK in a disposable directory,
copy [the diagnostic program](pilots/schema-format/go_config_schema_native.go.txt)
to `schema_probe/main.go` inside the SDK module and run Go 1.26:

```sh
go run ./schema_probe > /tmp/go-schema-native.json
```

From a checkout of CueTax, compare that capture against the independent
ordered token roster and exact schema declarations:

```sh
python -B pilots/schema-format/go_config_schema_native_review.py /tmp/go-schema-native.json
```

The [recorded summary](pilots/schema-format/observed-go-config-schema.json)
is a local serialization experiment. It deliberately reports unavailable
evidence separately from changed evidence.

## Downstream relay boundary

[Actual Node relay replay](pilots/schema-format/NODE-SCHEMA-RELAY.md):
the earlier exact Go capture can still be rounded by an ordinary
JavaScript intermediary; verify the final captured schema independently.
