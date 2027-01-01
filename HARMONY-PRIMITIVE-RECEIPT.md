# Prepare a narrowly equivalent tool declaration for Harmony display

A model-facing tool declaration can display `any` even though the
independent runtime schema accepts only specified primitive values.
[OpenAI Harmony #173](https://github.com/openai/harmony/issues/173)
motivated this separate local experiment. No model is invoked.

The optional preparation helper handles an **explicitly selected
top-level property** of an object schema: unconstrained primitive
`anyOf` branches, direct local `#/$defs/Name` references to such branches
or plain primitive types, and already explicit primitive type lists.
It makes a separate display copy, keeping the original schema for
runtime validation. Selected properties with constraints, ref siblings,
nested/remote references or object/array unions are refused, not silently
widened. Other properties are untouched and not qualified by this check.
In particular, nested array union precedence is outside scope.
TypeScript rendering also cannot express the integer/number distinction
in full; do not replace the actual validator with the rendering.

## Local native observations

Using OpenAI Harmony 0.0.8, jsonschema 4.26.0 and Pydantic 2.13.4,
with the official SHA-pinned public vocabulary loaded locally,
24 real tool declaration pairs were rendered and compared against
independently stated primitive display types. The original renderer
displayed the wrong type in 18 of 24 conditions. All 24 prepared
declarations match the expected display type. All 240 independent JSON
Schema Draft 2020-12 input-value probe pairs agree before and after
preparation; no model inference, tool dispatch or external request is
performed by the replay. Public vocabulary retrieval is a separate
installation prerequisite.

[Native capture](harmony-primitive-observed.json), SHA-256
`fe1a3d1925d9abd00e0a82fe64e83b042e77b20b4ea59b1a9d7885df9b9fa1bc`.

## Use it locally

Provide a trusted original schema file and its independently approved
SHA-256, then name only the top-level property you intend to prepare:

```sh
python -S -B harmony_primitive_prepare.py schema.json --require-source-sha256 APPROVED_SHA256 --property value
python -S -B -m unittest test_harmony_primitive_prepare
```

The command prints a new JSON declaration to stdout, never writes
the original file, rejects duplicate members/nonfinite constants, preserves exact unselected decimal values, and
returns 2 when the chosen preparation is unavailable. Keep the original
schema and independently validate actual runtime arguments. This
is a bounded 1 MiB local document check, not a whole-schema renderer
or a general-purpose compiler.

To reproduce native observations, install the exact packages above,
download the [official vocabulary](https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken)
as `o200k_base.tiktoken` in a new local directory, verify its SHA-256
`446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d`,
set `TIKTOKEN_ENCODINGS_BASE` to that directory using the library's
supported offline loading option, then run
`python -B harmony_primitive_replay.py`. No API key or account is needed.
