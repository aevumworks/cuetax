# Generated map schema can admit keys the runtime rejects

[Pydantic #14708](https://github.com/pydantic/pydantic/issues/14708)
reports that dictionary-key patterns become `patternProperties` without
closing the allowed key roster. JSON Schema's patternProperties applies a
value schema to keys matching a pattern; by itself it does not reject
unmatched names. This matters at tool-argument or data-contract boundaries,
even if the runtime later correctly rejects the object.

Independent native experiment: Pydantic 2.13.4 and 2.14.4,
jsonschema 4.26.0 Draft 2020-12. Three explicitly selected ASCII patterns,
three strict primitive value types, two name-length policies, 217 named
single/multi-key and empty object inputs per schema. Each version yields
3,906 comparisons. The actual Pydantic validator and the independent
small Python oracle match in all cases; the generated JSON Schema
accepts 2,083 inputs that the runtime rejects. Across both versions,
4,166 false admissions in 7,812 comparisons. Explicitly closing the map
with `additionalProperties: false` and retaining the key pattern within
`propertyNames` eliminates every tested false admission while preserving
all name-length rules.

```python
from pattern_map_schema import close_map
pattern = "^[a-z]+$"
generated = {"type": "object", "patternProperties": {pattern: {"type": "integer"}}}
print(close_map(generated, pattern))
```

This is a deliberately narrow opt-in closure, **not** a universal
Pydantic/JSON Schema compatibility fix. It requires an independently
approved pattern, one flat value type and no unrelated properties or
schema composition. Conflicting or explicitly open maps are refused.
The fixture's keys are ASCII strings without line breaks and its JSON
values exclude floating-point numbers (JSON Schema integer semantics and
Pydantic strict integers need not agree for floats). Regex-engine
differences or coercion outside the tested profile are not addressed.
No live AI API or upstream changes.

```sh
python -S -B -m unittest test_pattern_map_schema
python -B pattern_map_replay.py
```

The first command needs no packages. The second replays the actual
pinned Pydantic and jsonschema comparison; separate reports hold the two
version results. Do not automatically close arbitrary third-party maps.

## Review an explicit published map policy without dependencies

The fixed plan declares 18 named key/value/length policies. The captured
Pydantic 2.13.4 generated schemas match 0/18 exact closed-map contracts;
the corresponding explicitly closed schemas match all 18.

```sh
python -S -B pattern_map_review.py examples/pattern-map-plan.json examples/pattern-map-generated.json --require-plan-sha256 67783934bf815285d20b2e05dfdc1c0e2fd2fbb9d19f9d1db99a52e75426e5b6
python -S -B pattern_map_review.py examples/pattern-map-plan.json examples/pattern-map-closed.json --require-plan-sha256 67783934bf815285d20b2e05dfdc1c0e2fd2fbb9d19f9d1db99a52e75426e5b6
```

Exit 1 (different) and 0 (match) respectively; 2 denotes invalid or
stale input. This intentionally exact structural contract is not a
general JSON Schema semantic-equivalence proof. The approved plan hash
must be provided separately. The tool refuses duplicate IDs or JSON keys,
checks the complete roster and differentiates false from the number zero.
It never changes a delivered schema or sends it to an AI endpoint.
