# Verify exact numeric schemas after the last relay

The [native Go SDK study](../../GO-CONFIG-SCHEMA-RECEIPT.md) kept exact
function schema numbers with archived `json.RawMessage` in the tested
generated field. That receipt covers one serialization boundary. A
subsequent JavaScript relay can change the numeric values even when
the prior SDK handed off exact bytes.

## Native Node 24.24.0

Twenty independently declared synthetic numeric literals appear at
both a maximum and one-member enum inside the selected function
parameters; a description string preserves the original token. The
actual runtime parses/serializes the fixture and returns base64 of the
**final UTF-8 serialized bytes** from a local subprocess. No server,
network request, SDK invocation, tool execution or API key is used.
The existing selected-configuration schema verifier compares the bytes
against the original independent plan with exact decimal arithmetic.
A separate fixed-pointer lexical check distinguishes spelling.

| Native route | Exact mathematical schema | Numeric spellings at both pointers |
| --- | ---: | ---: |
| Forward archived bytes | 20/20 | 20/20 |
| Ordinary parse/stringify | 10/20 | 7/20 |
| Source-aware parse/stringify | 20/20 | 20/20 |
| Source-aware, then ordinary | 10/20 | 7/20 |
| Two source-aware hops | 20/20 | 20/20 |
| Spread raw wrapper into plain object | 0/20 | 0/20 |
| Omit / explicitly null parameters | 0/20 each | 0/20 each |

The exact Go RawMessage capture checked in from the earlier actual SDK
experiment also passes byte-forwarding and source-aware hops, but fails
after an ordinary hop; no Go code is rerun in this experiment. The
finite integer 9007199254740993 becomes 9007199254740992 under ordinary
Node parsing; 1e-1000 becomes 0, and 1e309 becomes null. Ordinary Number
equality cannot distinguish 9007199254740992 from 9007199254740993.
Different spellings of one mathematical value, such as 1.0 versus 1,
still pass the semantic receipt. Negative zero is treated as mathematical
zero; the lexical test distinguishes it.

The documented source-aware mechanism uses the primitive reviver
[context.source](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/JSON/parse)
and [JSON.rawJSON](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/JSON/rawJSON).
The wrapper is an object, not an ordinary number for validation,
arithmetic or copying. Feature detection is required. A relay that does
not need to modify the schema should preserve the approved raw bytes
instead. This is a documented transport property, not a Node/SDK bug
or a claim that any service accepts these extreme values.

```sh
python -m pip install jsonschema==4.26.0
python -B pilots/schema-format/node_schema_relay_replay.py
```

Existing verifier: independently pin intended schema and select exactly
one item/operation/function, then review the **last** captured JSON
with `go_config_schema_review.py`. It validates declaration identity
only, not schema semantics, and never authorizes dispatch. The additional
lexical diagnostic is specific to the fixed example's two pointers.
No duplicate OpenAI Go issue is needed.

[Captured native report](observed-node-schema-relay.json)
