# Per-use schema annotation acceptance

A reused definition can retain the right type while dropping a specific
property's description, title or default. [Python GenAI #3618](https://github.com/googleapis/python-genai/issues/3618)
reports this conversion behavior.

Actual local Google GenAI 3.12.0 conversion, six parameter types
(string, boolean, integer, number, object, array); each has two
references to one shared definition, an explicitly inlined control,
and an annotation inherited from the shared definition. Expected
per-use metadata was specified independently before conversion.

All 36 selected explicit annotation fields on the two reference
properties per case differed: descriptions fell back to shared text,
and specific titles/defaults were missing. All 24 selected fields in
the inline or inherited controls matched, including false, zero,
empty string, objects and arrays. No SDK client or API call was made.

```sh
python -S -B -m unittest test_schema_annotation_receipt
# Optional native replay:
python -m pip install google-genai==3.12.0 pydantic==2.14.4
python -B schema_annotation_replay.py > actual.json
```

The independent receiver accepts a JSON plan mapping approved
top-level property names to explicitly required description, title
and/or default fields, and a JSON object containing the converted
`properties` mapping.

```sh
python -S -B schema_annotation_receipt.py plan.json converted.json --require-plan-sha256 APPROVED_PLAN_SHA256
```

Lexical JSON comparison distinguishes false from zero, and absent
from explicit null. It checks the requested annotation contract, not
general JSON Schema validation, arbitrary reference resolution or
defaults being applied to resulting values. This is not a claim that
annotations are validation assertions, nor a general merge rule for
reference siblings. Exit 0 matches, 1 differs, 2 unavailable.

## Explicit pre-conversion adapter

For a deliberately narrow schema subset, prepare a copy with approved
annotation-only top-level local definition uses inlined:

```sh
python -S -B schema_annotation_prepare.py source.json selected.json --require-source-sha256 APPROVED_SOURCE_SHA256 --require-plan-sha256 APPROVED_PLAN_SHA256
```

The plan contains only selected referencing property names and their
literal sibling annotations, which must agree with the pinned source.
The adapter refuses constraint siblings, non-simple local references,
nested references and unsupported definition keywords; it leaves
unselected uses and definitions untouched. It outputs the proposed
schema to stdout without writing the input. This is an explicitly
chosen annotation projection, not a general JSON Schema reference
merger or semantic-equivalence guarantee.

The same six real SDK conversions after preparation preserved all
60 selected fields (36 prior differences become zero) and their
nonannotation output structures matched exactly. Replay the native
controls with `python -B schema_annotation_replay.py --prepared`.
