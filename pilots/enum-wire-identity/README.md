# Canonical enum tokens, schema literals and actual parser identity

[OpenAI Java #1520](https://github.com/openai/openai-java/issues/1520)
reports schema/parser disagreement for annotation-defined enum values.
The native Java 21 probe runs the actual installed SDK 5.12.0 runtime
JAR (SHA-256 checked) and its existing schema extraction, serialization
and strict callback argument parser. It also runs the same installed
Victools generator using the two JacksonModule options named in the
report, not a patched SDK. No API, model, tool dispatch or generated
output is involved.

Eight invented enum shapes: plain, JsonProperty, JsonValue method and
field, numeric JsonValue method and field, a duplicate wire token, and
JsonAlias. The original schema satisfies 1/8 canonical typed mappings.
The two options satisfy 3/8 (plain, property and alias) in this exact
library/version/fixture; both method and field JsonValue cases still
generate constant names. An explicitly constructed enum schema from
the known fixture wire mapping satisfies 7/8. The eighth is intrinsically
ambiguous: two distinct symbols serialize as the same token and parsing
returns one. A schema listing that single token cannot recover both
symbols. Extra parse-only aliases do not make a closed canonical schema
incorrect.

The [receipt](receipt.py) checks the independently approved literal
names, exact typed wire tokens, and observed parse projections. It
does not infer canonical symbols from arbitrary Java source, validate
the entire schema, or promise any provider's structured-output behavior.
Supported tokens: strings, booleans, safe integers (no floating-point
coercion). Duplicate canonical token identities, duplicate schema
tokens, missing/extra tokens, missing observations and wrong projections
all fail. Type conflicts and malformed evidence refuse.
Only mismatch counts are emitted.

```sh
python -S -B pilots/enum-wire-identity/receipt.py approved.json observed.json --require-contract-sha256 PIN
```

Contract schema `cuetax.enum-wire-identity.v1` with `mapping`, a list of
`{"symbol":"READY","wire":10}` records. Observation has `schema`
(the literal property schema, e.g. `{"type":"integer","enum":[10]}`)
and `parsed` (a list of `{"wire":10,"symbol":"READY"}`, or null symbol
for parser rejection). Use independently approved semantics and trusted
local observations. Exit 0 match, 1 mismatch, 2 unavailable.

```sh
cd pilots/enum-wire-identity
mvn -B -DincludeScope=runtime -Dmdep.outputFile=classpath.txt org.apache.maven.plugins:maven-dependency-plugin:3.8.1:build-classpath
java --class-path "$(cat classpath.txt)" EnumProbe.java > raw.json
python -B review_probe.py raw.json
```

[Recorded eight native cases](observed.json).
