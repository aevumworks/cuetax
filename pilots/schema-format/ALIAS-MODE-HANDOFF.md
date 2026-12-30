# An input schema is not always the serialization contract

For model transitions involving Pydantic aliases and computed fields,
validation and serialization schemas can deliberately differ. Merely
switching the schema mode is not sufficient to preserve the intended
field/value association.

## Native Pydantic 2.13.4 replay

Two fictional input objects have integer `requestId` and `quantity`.
The model uses different serialization names (`jobId` and `units`)
and an explicit computed field `billableUnits`. The independently
approved result maps both source fields and specifies the derived value.

| Actual output policy | Serialization schema accepts | Independent intent matches (2 cases) |
| --- | --- | --- |
| Default dump using internal names | no | 0 |
| Alias-aware dump | yes | 2 |
| Alias-aware round-trip dump | no | 0 |
| Alias-aware exclusion of computed fields | no | 0 |
| Deliberately wrong computed value | yes | 0 |
| Deliberately swapped integer field values | yes | 0 |

Both fixture inputs validate under the validation schema (12 output observations). All outputs
are rejected by that input schema; six accept the serialization schema,
but four of those six carry wrong values. This is expected scoped
behavior, not a claim of an SDK or provider defect.

For a real handoff, retain independent source bytes and approve a
flat scalar mapping plan:

```json
{
  "source_sha256": "REPLACE_WITH_INDEPENDENT_SOURCE_DIGEST",
  "aliases": {"requestId": "jobId", "quantity": "units"},
  "derived": {"billableUnits": 6}
}
```

```sh
python -S -B pilots/schema-format/alias_handoff_receipt.py approved-plan.json source.json output.json --require-plan-sha256 APPROVED_PLAN_DIGEST
```

This standard-library receipt requires a complete noncolliding source
mapping and separately supplied expected derived values. It compares
flat scalar output keys, exact decoded value kinds (including integer
versus decimal), and values; duplicate keys and ambiguous/nonfinite
inputs are unavailable. It prints counts and hashes, not keys or values.
Exit 0 means match, 1 differs, 2 unavailable. It does not compute derived
values, import arbitrary model code, guarantee JSON Schema conformance,
infer correct aliases from a candidate, or perform any network call.

```sh
python -m pip install pydantic==2.13.4 jsonschema==4.26.0
python -B pilots/schema-format/alias_mode_replay.py
python -S -B -m unittest discover -s pilots/schema-format -p test_alias_handoff_receipt.py
```

[Native observation matrix](observed-alias-mode.json) is replayed in CI.
